"""Fotos reduzidas no DOCX do RFIP, da Vistoria Cautelar e da Residencial (BL-T148, continuação da T56).

Sem banco e sem rede: imagens sintéticas geradas com Pillow e os templates versionados.
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path
from types import ModuleType

import pytest
from docx import Document
from docx.image.exceptions import UnrecognizedImageError
from docx.shared import Mm
from PIL import ExifTags, Image, UnidentifiedImageError

from app.services.report_generator import (
    rfip_pipeline,
    vistoria_cautelar_pipeline,
    vistoria_residencial_pipeline,
)
from app.services.report_generator.ltip_pipeline import LADO_MAX_FOTO_DOCX_PX

PIPELINES = [rfip_pipeline, vistoria_cautelar_pipeline, vistoria_residencial_pipeline]


def _jpeg(tamanho: tuple[int, int], orientacao: int | None = None) -> bytes:
    pequeno = (max(1, tamanho[0] // 8), max(1, tamanho[1] // 8))
    imagem = Image.effect_noise(pequeno, 60).convert("RGB").resize(tamanho, Image.BICUBIC)
    exif = Image.Exif()
    if orientacao is not None:
        exif[ExifTags.Base.Orientation] = orientacao
    buffer = io.BytesIO()
    imagem.save(buffer, format="JPEG", quality=90, exif=exif)
    return buffer.getvalue()


def _png_transparente(tamanho: tuple[int, int]) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGBA", tamanho, (0, 0, 0, 0)).save(buffer, format="PNG")
    return buffer.getvalue()


def _contexto(pipeline: ModuleType, chaves: list[str]) -> dict:
    if pipeline is rfip_pipeline:
        return {
            "ocorrencias": [
                {"seq_numero": n, "sistema": "Estrutura", "fotos": [{"storage_key": chave}]}
                for n, chave in enumerate(chaves, start=1)
            ]
        }
    itens = [{"storage_key": chave} for chave in chaves]
    return {"figuras": itens} if pipeline is vistoria_cautelar_pipeline else {"fotos": itens}


def _midias(caminho: Path) -> list[bytes]:
    with zipfile.ZipFile(caminho) as pacote:
        return [pacote.read(n) for n in pacote.namelist() if n.startswith("word/media/")]


def _fotos_embutidas(caminho: Path) -> list[Image.Image]:
    # Os templates trazem o logo em PNG; as fotos dos testes são JPEG.
    return [Image.open(io.BytesIO(m)) for m in _midias(caminho) if m.startswith(b"\xff\xd8")]


def _tamanhos_em_emu(caminho: Path) -> list[tuple[int, int]]:
    return [(forma.width, forma.height) for forma in Document(str(caminho)).inline_shapes]


@pytest.mark.parametrize("pipeline", PIPELINES)
def test_fotos_grandes_sao_reduzidas_sem_mudar_a_largura(
    pipeline: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fotos = {"a.jpg": _jpeg((3000, 2000)), "b.jpg": _jpeg((1500, 2400))}
    contexto = _contexto(pipeline, list(fotos))
    originais = dict(fotos)

    reduzido = tmp_path / "reduzido.docx"
    pipeline.gerar_docx(contexto, fotos, reduzido)
    # Referência: o mesmo laudo sem redução (comportamento anterior).
    monkeypatch.setattr(pipeline, "_reduzir_fotos", lambda *_: {})
    inteiro = tmp_path / "inteiro.docx"
    pipeline.gerar_docx(contexto, fotos, inteiro)

    assert fotos == originais
    imagens = _fotos_embutidas(reduzido)
    assert len(imagens) == 2
    assert all(max(imagem.size) == LADO_MAX_FOTO_DOCX_PX for imagem in imagens)
    assert reduzido.stat().st_size < inteiro.stat().st_size - sum(map(len, fotos.values())) // 2

    antes, depois = _tamanhos_em_emu(inteiro), _tamanhos_em_emu(reduzido)
    assert len(antes) == len(depois)
    for (largura_antes, altura_antes), (largura_depois, altura_depois) in zip(antes, depois, strict=True):
        assert largura_depois == largura_antes
        # Fora do RFIP a altura vem dos pixels reduzidos: arredondamento de até 1 px.
        assert altura_depois == pytest.approx(altura_antes, rel=0.005)


@pytest.mark.parametrize("pipeline", PIPELINES)
def test_foto_pequena_vai_sem_recodificar(pipeline: ModuleType, tmp_path: Path) -> None:
    pequena = _jpeg((400, 300))
    destino = tmp_path / "x.docx"
    pipeline.gerar_docx(_contexto(pipeline, ["p.jpg"]), {"p.jpg": pequena}, destino)
    assert pequena in _midias(destino)


@pytest.mark.parametrize(
    ("pipeline", "erro"),
    [
        (rfip_pipeline, UnidentifiedImageError),
        (vistoria_cautelar_pipeline, UnrecognizedImageError),
        (vistoria_residencial_pipeline, UnrecognizedImageError),
    ],
)
def test_foto_invalida_falha_como_antes(pipeline: ModuleType, erro: type[Exception], tmp_path: Path) -> None:
    with pytest.raises(erro):
        pipeline.gerar_docx(_contexto(pipeline, ["r.jpg"]), {"r.jpg": b"isto nao e uma imagem"}, tmp_path / "x.docx")


@pytest.mark.parametrize("pipeline", PIPELINES)
def test_foto_ausente_continua_levantando_keyerror(pipeline: ModuleType, tmp_path: Path) -> None:
    with pytest.raises(KeyError, match=r"falta\.jpg"):
        pipeline.gerar_docx(_contexto(pipeline, ["falta.jpg"]), {}, tmp_path / "x.docx")


def test_rfip_foto_girada_pelo_exif_nao_deforma(tmp_path: Path) -> None:
    # Gravada 3000x1500 com orientação 6: a redução gira os pixels para retrato.
    destino = tmp_path / "x.docx"
    rfip_pipeline.gerar_docx(_contexto(rfip_pipeline, ["g.jpg"]), {"g.jpg": _jpeg((3000, 1500), 6)}, destino)

    (imagem,) = _fotos_embutidas(destino)
    assert imagem.size == (320, 640)
    _, altura_caixa_mm = rfip_pipeline._caixa_foto_mm()
    largura, altura = max(_tamanhos_em_emu(destino), key=lambda tamanho: tamanho[1])
    assert altura == pytest.approx(Mm(altura_caixa_mm), rel=0.005)
    assert largura / altura == pytest.approx(0.5, rel=0.005)


def test_assinatura_da_cautelar_nao_e_reduzida(tmp_path: Path) -> None:
    assinatura = _png_transparente((1600, 600))
    contexto = {"figuras": [{"storage_key": "a.jpg"}], "assinatura_storage_key": "assinatura.png"}
    fotos = {"a.jpg": _jpeg((2000, 1500)), "assinatura.png": assinatura}
    destino = tmp_path / "x.docx"
    vistoria_cautelar_pipeline.gerar_docx(contexto, fotos, destino)

    assert assinatura in _midias(destino)
    (figura,) = _fotos_embutidas(destino)
    assert max(figura.size) == LADO_MAX_FOTO_DOCX_PX
    larguras = [largura for largura, _ in _tamanhos_em_emu(destino)]
    assert Mm(vistoria_cautelar_pipeline.LARGURA_FIGURA_DOCX_MM) in larguras
    assert Mm(vistoria_cautelar_pipeline.LARGURA_ASSINATURA_DOCX_MM) in larguras
