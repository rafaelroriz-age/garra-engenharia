"""Identificação do responsável no LTIP vem do cadastro, não do template (T208, DEC-25).

Só dados fictícios. PDF: confere o HTML que o WeasyPrint recebe (ele só carrega no container).
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.report_generator import (
    contexto_comum,
    ltip_pipeline,
    vistoria_residencial_pipeline,
)
from app.services.report_generator.ltip_contexto import validar_contexto_ltip

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
FISCAL = {
    "nome": "Beltrana Fictícia",
    "titulo_profissional": "Engenheira Mecânica",
    "crea": "0000000001/D-XX",
    "email": "beltrana@exemplo.invalid",
    "telefone": "(00) 90000-0001",
}
REGISTRO = "Engenheira Mecânica - CREA nº 0000000001/D-XX"
CONTATO = "beltrana@exemplo.invalid / (00) 90000-0001"
DADO_PESSOAL = re.compile(
    r"[\w.+-]+@[\w-]+\.\w|\(\d{2}\)\s*9?\s*\d{4}-?\d{4}|CREA[^{}<\n]{0,12}\d{4,}|\d{3}\.\d{3}\.\d{3}-\d{2}|Eng\. Civil",
    re.IGNORECASE,
)


def _contexto(**fiscal: str | None) -> dict:
    return {
        "edificacao": {"nome": "Edifício Fictício"},
        "fiscal": {**FISCAL, **fiscal},
        "contrato": {"art_fiscalizacao": "ART-0001"},
        "data_emissao": "2026-12-31",
        "ocorrencias": [],
    }


def _rodape_html(contexto: dict) -> str:
    """Valor da propriedade `content` do rodapé, ainda com os escapes do CSS."""
    html = ltip_pipeline.renderizar_html(contexto, {})
    return re.search(r'@bottom-center \{\s*content: "([^"\n]*)";\n', html)[1]


def _xml(caminho: Path, parte: str) -> str:
    with zipfile.ZipFile(caminho) as pacote:
        return "\n".join(pacote.read(n).decode("utf-8") for n in pacote.namelist() if re.match(parte, n))


def _rodape_docx(contexto: dict, destino: Path) -> str:
    from docx import Document

    ltip_pipeline.gerar_docx(contexto, {}, destino)
    paragrafos = Document(str(destino)).sections[0].footer.paragraphs
    assert len(paragrafos) == 1
    return paragrafos[0].text


@pytest.mark.parametrize("pasta", ["ltip", "rfip", "rfo", "vistoria_cautelar", "vistoria_residencial"])
def test_template_versionado_nao_traz_responsavel_fixo(pasta: str) -> None:
    # Única exceção: o contato institucional da empresa, impresso no cabeçalho do RFO.
    textos = [
        p.read_text(encoding="utf-8").replace("contato@construtoragarra.com", "")
        for p in (TEMPLATES / pasta).iterdir()
        if p.suffix in (".json", ".j2")
    ]
    for docx in (TEMPLATES / pasta).glob("*.docx"):
        textos.append(re.sub(r"<[^>]+>", " ", _xml(docx, r"(word|docProps)/.*\.xml$")).replace("contato@construtoragarra.com", ""))
    assert len(textos) == 3
    for texto in textos:
        sem_css = re.sub(r"base64,[A-Za-z0-9+/=]+", "", texto)
        assert DADO_PESSOAL.findall(sem_css) == []


def test_pdf_usa_titulo_registro_e_contato_do_cadastro() -> None:
    assert _rodape_html(_contexto()) == f"{REGISTRO}\\A {CONTATO}"
    html = ltip_pipeline.renderizar_html(_contexto(), {})
    assert html.count("Beltrana Fictícia") == 2  # capa e conclusão
    assert "Engenheira Mecânica — CREA nº 0000000001/D-XX<br>" in html


def test_docx_usa_titulo_registro_e_contato_do_cadastro(tmp_path: Path) -> None:
    destino = tmp_path / "laudo.docx"
    assert _rodape_docx(_contexto(), destino) == f"{REGISTRO}\n{CONTATO}"
    assert _xml(destino, r"word/document\.xml").count("Beltrana Fictícia") == 2


@pytest.mark.parametrize("vazio", [None, "", "  ", "—"])
@pytest.mark.parametrize(
    ("ausentes", "esperado"),
    [
        (("titulo_profissional",), ["CREA nº 0000000001/D-XX", CONTATO]),
        (("email",), [REGISTRO, "(00) 90000-0001"]),
        (("telefone",), [REGISTRO, "beltrana@exemplo.invalid"]),
        (("titulo_profissional", "email", "telefone"), ["CREA nº 0000000001/D-XX"]),
    ],
)
def test_opcional_ausente_some_sem_rotulo_nem_linha_vazia(
    ausentes: tuple[str, ...], esperado: list[str], vazio: str | None, tmp_path: Path
) -> None:
    contexto = _contexto(**dict.fromkeys(ausentes, vazio))
    assert _rodape_html(contexto) == "\\A ".join(esperado)
    assert _rodape_docx(contexto, tmp_path / "laudo.docx") == "\n".join(esperado)
    if "titulo_profissional" in ausentes:
        assert re.search(r"<br>\s*CREA nº 0000000001/D-XX<br>\s*ART nº", ltip_pipeline.renderizar_html(contexto, {}))


def test_obrigatorio_ausente_segue_a_validacao_da_emissao() -> None:
    responsavel = SimpleNamespace(
        nome="Beltrana Fictícia", titulo_profissional=None, crea=" ", rnp=None, email=None, telefone=None
    )
    contexto = {**_contexto(), "fiscal": contexto_comum.fiscal_ctx(responsavel)}
    assert validar_contexto_ltip(contexto) == ["fiscal.crea"]


def test_valor_do_cadastro_nao_escapa_da_string_css_nem_do_xml(tmp_path: Path) -> None:
    hostil = 'Eng. "A" & \\B </style><b>'
    contexto = _contexto(titulo_profissional=hostil)
    rodape = _rodape_html(contexto)
    assert not re.search(r"[<>&]", rodape)
    decodificado = re.sub(r"\\([0-9a-f]+) ", lambda m: chr(int(m[1], 16)), rodape.split("\\A ")[0])
    assert decodificado == f"{hostil} - CREA nº 0000000001/D-XX"
    assert _rodape_docx(contexto, tmp_path / "laudo.docx").startswith(f"{hostil} - CREA nº")


def test_medidas_do_layout_nao_mudaram() -> None:
    layout = json.loads((TEMPLATES / "ltip" / "layout.json").read_text(encoding="utf-8"))
    assert layout["pagina"]["margens_cm"] == {"esquerda": 2.01, "direita": 1.99, "superior": 2.79, "inferior": 1.91}
    assert layout["tipografia"]["legenda_pt"] == 9.0
    assert layout["rodape"]["topo_pt"] == 788.0 and len(layout["rodape"]["linhas"]) == 2
    html = (TEMPLATES / "ltip" / "ltip_template.html.j2").read_text(encoding="utf-8")
    assert "font-size: 9.0pt;\n      white-space: pre-line;" in html


def test_vistoria_residencial_sem_titulo_nao_supoe_engenharia_civil(tmp_path: Path) -> None:
    from docx import Document

    base = {"imovel": {"unidade": "Unidade 1"}, "edificacao": {"nome": "Edifício Fictício"}}
    for titulo, capa, registro in (
        ("Engenheira Mecânica", "ENGENHEIRA MECÂNICA BELTRANA FICTÍCIA", REGISTRO),
        (None, "BELTRANA FICTÍCIA", "CREA nº 0000000001/D-XX"),
    ):
        contexto = {**base, "fiscal": {**FISCAL, "titulo_profissional": titulo}}
        html = vistoria_residencial_pipeline.renderizar_html(contexto, {})
        assert f"      {capa}<br>" in html
        assert html.count(f"<div>{registro}</div>") == 2  # rodapé e assinatura
        destino = tmp_path / "vistoria.docx"
        vistoria_residencial_pipeline.gerar_docx(contexto, {}, destino)
        documento = Document(str(destino))
        paragrafos = [p.text for p in documento.paragraphs]
        assert capa in paragrafos and registro in paragrafos
        assert registro in [p.text for p in documento.sections[0].footer.paragraphs]
