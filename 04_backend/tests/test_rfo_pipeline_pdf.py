"""PDF real do RFO pelo caminho da emissão (R-19).

Chama `rfo_pipeline.gerar_pdf` sem mock do WeasyPrint, com contexto sintético
(nada do cliente) e imagens pequenas geradas em memória. Não usa banco nem rede
(o `url_fetcher` do pipeline só serve as fotos registradas): as fotos vão ao WeasyPrint pelo `url_fetcher` (DEC-41). Onde o WeasyPrint não
carrega (GTK/Pango ausentes no Windows) os testes são pulados com o motivo.
"""
from __future__ import annotations

import io
import re
from pathlib import Path

import pytest
from PIL import Image

from app.services.report_generator import rfo_pipeline


def _exigir_weasyprint() -> None:
    try:
        import weasyprint  # noqa: F401
    except (ImportError, OSError) as erro:
        pytest.skip(
            "WeasyPrint indisponível nesta máquina "
            f"({type(erro).__name__}): só carrega no container de 05_infra (GTK/Pango ausentes no Windows)."
        )


def _imagem(formato: str, cor: tuple[int, int, int], tamanho: tuple[int, int]) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(buffer, format=formato)
    return buffer.getvalue()


@pytest.fixture
def fotos_bytes() -> dict[str, bytes]:
    return {
        "sint/visita-1.jpg": _imagem("JPEG", (200, 30, 30), (64, 48)),
        "sint/visita-2.png": _imagem("PNG", (30, 160, 30), (48, 64)),
    }


@pytest.fixture
def contexto() -> dict:
    return {
        "inspecao": {"id": "00000000-0000-0000-0000-000000000001", "tipo": "RFO", "status": "em_andamento"},
        "contrato": {
            "numero": "CT-SINT-0001",
            "tipo_servico": "Fiscalização",
            "objeto": "Impermeabilização sintética da laje",
            "data_inicio": "05/01/2026",
            "prazo_dias": 50,
            "art_fiscalizacao": "ART-SINT-1",
            "observacoes_gerais": None,
        },
        "edificacao": {
            "nome": "Edificio Sintetico Alfa",
            "endereco": "Rua Inventada, 10",
            "cep": "00000-000",
            "tipologia": "residencial",
            "sistema_construtivo": None,
            "descricao_pavimentos": None,
            "area_total_m2": None,
        },
        "fiscal": {"nome": "Eng. Fiscal Sintetico", "crea": "0000-XX", "email": "fiscal@exemplo.invalid", "telefone": None},
        "executores": [
            {
                "razao_social": "Executora Sintetica Ltda",
                "cnpj": "00.000.000/0001-00",
                "endereco": None,
                "art_execucao": "ART-SINT-9",
                "responsavel_legal": None,
                "rte": None,
            }
        ],
        "nbrs": [{"codigo_nbr": "NBR 9575", "descricao": "Impermeabilizacao"}],
        "visitas": [
            {
                "id": "v1",
                "seq_numero": 1,
                "data": "06/01/2026",
                "servicos_executados": "Escarificacao do substrato\nAplicacao de primer",
                "observacoes": "Infiltracao sintetica no pilar P7\nFissura sintetica na viga V2",
                "mao_obra": [{"funcao": "Pedreiro", "quantidade": 2}],
                "medicoes": [{"descricao": "Area tratada", "quantidade": 120.5, "unidade": "m2"}],
                "fotos": [
                    {"storage_key": "sint/visita-1.jpg", "legenda": "Legenda sintetica um", "ordem": 1},
                    {"storage_key": "sint/visita-2.png", "legenda": "Legenda sintetica dois", "ordem": 2},
                ],
            },
            {
                "id": "v2",
                "seq_numero": 2,
                "data": "07/01/2026",
                "servicos_executados": "Manta asfaltica",
                "observacoes": None,
                "mao_obra": [],
                "medicoes": [],
                "fotos": [],
            },
        ],
        "ocorrencias": [
            {
                "id": "o1",
                "seq_numero": 1,
                "sistema": "Impermeabilizacao",
                "subsistema": None,
                "localizacao": "Laje de cobertura",
                "situacao": "aberta",
                "classificacao": "anomalia",
                "tipo_anomalia": None,
                "tipo_falha": None,
                "grau_risco": None,
                "prioridade": None,
                "descricao": "Descricao sintetica da ocorrencia OC-SINT-1",
                "fotos": [],
            }
        ],
    }


def _texto_do_pdf(caminho: Path) -> tuple[int, str]:
    from pypdf import PdfReader

    leitor = PdfReader(str(caminho))
    texto = " ".join(pagina.extract_text() or "" for pagina in leitor.pages)
    return len(leitor.pages), re.sub(r"\s+", " ", texto)


@pytest.fixture
def pdf_gerado(contexto: dict, fotos_bytes: dict[str, bytes], tmp_path: Path) -> tuple[Path, dict, str, int]:
    _exigir_weasyprint()
    destino = tmp_path / "rfo.pdf"
    metricas = rfo_pipeline.gerar_pdf(contexto, fotos_bytes, destino)
    paginas, texto = _texto_do_pdf(destino)
    return destino, metricas, texto, paginas


def test_pdf_real_do_rfo_tem_cabecalho_e_paginas(pdf_gerado) -> None:
    destino, metricas, _texto, paginas = pdf_gerado
    assert destino.read_bytes().startswith(b"%PDF")
    assert paginas >= 1
    assert metricas["n_paginas"] == paginas
    assert metricas["tamanho_bytes"] == destino.stat().st_size


def test_pdf_real_do_rfo_traz_identificadores_do_contexto(pdf_gerado) -> None:
    _destino, _metricas, texto, _paginas = pdf_gerado
    assert "Edificio Sintetico Alfa" in texto  # edificação
    assert "CT-SINT-0001" in texto  # contrato
    assert "Executora Sintetica Ltda" in texto
    assert "Eng. Fiscal Sintetico" in texto
    assert "Infiltracao sintetica no pilar P7" in texto  # seção "Ocorrências / Não Conformidades" da visita
    assert "Legenda sintetica um" in texto  # fotos entraram pelo url_fetcher
    assert "Legenda sintetica dois" in texto


def test_pdf_real_do_rfo_embute_as_imagens(pdf_gerado) -> None:
    from pypdf import PdfReader

    destino = pdf_gerado[0]
    leitor = PdfReader(str(destino))
    n_imagens = sum(len(pagina.images) for pagina in leitor.pages)
    # 2 fotos + a marca (logo) repetida por página, quando rasterizada; ao menos as 2 fotos.
    assert n_imagens >= 2


@pytest.mark.xfail(
    strict=True,
    reason="rfo_template.html.j2 não itera `ocorrencias` do contexto: só imprime `visita.observacoes` "
    "sob 'Ocorrências / Não Conformidades'. A descrição da Ocorrencia (tabela própria) não vai ao PDF.",
)
def test_pdf_real_do_rfo_traz_descricao_da_ocorrencia_do_contexto(pdf_gerado) -> None:
    assert "OC-SINT-1" in pdf_gerado[2]
