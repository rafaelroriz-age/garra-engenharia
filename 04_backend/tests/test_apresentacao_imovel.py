"""Apresentação do imóvel no laudo a partir do cadastro (reunião com o cliente, 2026-12-03).

Sem banco: parágrafo do "Objeto", tabela de caracterização e a impressão desses dados nos
templates versionados do LTIP (HTML e DOCX), do RFO e nos textos da Vistoria Residencial.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from jinja2 import DictLoader, Environment, select_autoescape

from app.services.report_generator import apresentacao_imovel as ap
from app.services.report_generator import ltip_pipeline, rfo_pipeline
from app.services.report_generator.vistoria_residencial_contexto import (
    texto_caracterizacao,
    texto_responsavel,
    texto_tipologia,
)

EDIFICACAO_1404 = {
    "nome": "Residencial Opus",
    "endereco": "Rua 10, nº 200, Setor Oeste, Goiânia-GO.",
    "cep": "74000-000",
    "area_total_m2": 18500.0,
    "sistema_construtivo": "Concreto armado",
    "tipologia_nbr12721": "R16-N",
    "objeto_vistoria": "unidade_autonoma",
    "unidade_identificacao": "1404",
    "unidade_pavimento": "14",
    "area_privativa_m2": 120.5,
    "area_comum_m2": 40.25,
    "fracao_ideal": 0.0123,
    "vagas_garagem": 2,
    "composicao_unidade": "3 quartos, sala, cozinha, 2 banheiros",
    "idade_real_anos": 1,
    "estado_conservacao": "Novo",
    "matricula_imovel": "123.456",
    "regime_incorporacao": "Patrimônio de afetação",
    "sistemas_vistoriados": ["Pisos", "Esquadrias"],
}
CONTRATO = {"nivel_inspecao": 2}
CONTRATANTE = {
    "nome": "Condomínio Opus",
    "cpf_cnpj": "00.000.000/0001-00",
    "representante_legal": "Maria Síndica",
    "representante_legal_cargo": "Síndica",
    "representante_legal_cpf": "000.000.000-00",
}


def _linhas(itens: list[dict[str, str]]) -> dict[str, str]:
    return {item["rotulo"]: item["valor"] for item in itens}


# --- parágrafo do Objeto --------------------------------------------------------------


def test_paragrafo_objeto_da_unidade_autonoma():
    texto = ap.paragrafo_objeto(EDIFICACAO_1404, CONTRATO, CONTRATANTE)
    assert texto.startswith(
        "O objeto deste laudo é a inspeção técnica da unidade autônoma nº 1404, localizada no 14º pavimento, "
        "do empreendimento Residencial Opus, situado em Rua 10, nº 200, Setor Oeste, Goiânia-GO."
    )
    assert "contratado por Condomínio Opus." in texto
    assert "matrícula nº 123.456." in texto
    assert "R16-N (Residência multifamiliar (térreo e 15 pavimentos-tipo), padrão normal)" in texto
    assert "A inspeção é de nível 2, conforme a ABNT NBR 16747." in texto
    assert texto.endswith("Sistemas vistoriados: Pisos; Esquadrias.")


def test_paragrafo_objeto_area_comum_e_edificacao_completa():
    comum = ap.paragrafo_objeto({"nome": "Ed. X", "objeto_vistoria": "area_comum"})
    assert (
        comum
        == "O objeto deste laudo é a inspeção técnica das áreas comuns do empreendimento Ed. X."
    )
    completa = ap.paragrafo_objeto(
        {"nome": "Ed. X", "endereco": "Rua A", "objeto_vistoria": "edificacao_completa"}
    )
    assert (
        completa
        == "O objeto deste laudo é a inspeção técnica da edificação Ed. X, situado em Rua A."
    )


def test_cadastro_antigo_sem_campos_do_laudo_nao_gera_apresentacao():
    antigo = {"nome": "Ed. Antigo", "endereco": "Rua B", "area_total_m2": 100.0}
    assert ap.paragrafo_objeto(antigo, {"nivel_inspecao": None}) is None
    assert ap.caracterizacao_imovel(antigo) == []
    # só o nível de inspeção já basta
    assert "nível 1" in ap.paragrafo_objeto(antigo, {"nivel_inspecao": 1})


def test_descricao_do_pavimento():
    assert ap.descricao_pavimento("14") == "14º pavimento"
    assert ap.descricao_pavimento("14º") == "14º pavimento"
    assert ap.descricao_pavimento("Térreo") == "pavimento térreo"
    assert ap.descricao_pavimento("3º andar") == "3º andar"
    assert ap.descricao_pavimento("Mezanino") == "pavimento Mezanino"
    assert ap.descricao_pavimento("  ") is None


def test_unidade_com_nome_proprio_sai_sem_numero():
    texto = ap.paragrafo_objeto({"nome": "Ed. X", "unidade_identificacao": "Apartamento 1404"})
    assert "da unidade autônoma Apartamento 1404, do empreendimento Ed. X." in texto


# --- caracterização ---------------------------------------------------------------------


def test_caracterizacao_imprime_so_o_que_foi_preenchido_formatado():
    linhas = _linhas(ap.caracterizacao_imovel(EDIFICACAO_1404, CONTRATO, CONTRATANTE))
    assert linhas["Contratante"] == "Condomínio Opus (00.000.000/0001-00)"
    assert linhas["Representante legal"] == "Maria Síndica, Síndica, CPF 000.000.000-00"
    assert linhas["Área privativa"] == "120,5 m²"
    assert linhas["Área comum"] == "40,25 m²"
    assert linhas["Área total construída"] == "18.500 m²"
    assert linhas["Fração ideal"] == "0,0123"
    assert linhas["Vagas de garagem"] == "2"
    assert linhas["Idade real"] == "1 ano"
    assert linhas["Objeto da vistoria"] == "Unidade autônoma"
    assert linhas["Nível de inspeção (ABNT NBR 16747)"].startswith("Nível 2")
    assert "Pavimentos" not in linhas  # descricao_pavimentos vazio
    assert all(valor for valor in linhas.values())


# --- templates ------------------------------------------------------------------------


def _contexto_ltip() -> dict:
    return {
        "edificacao": {"nome": "Residencial Opus"},
        "fiscal": {"nome": "Eng. Fulano", "crea": "1234567/D-GO", "rnp": "1012345678"},
        "contrato": {"art_fiscalizacao": "ART-0001"},
        "data_emissao": "2026-12-17",
        "objeto_paragrafos": [ap.paragrafo_objeto(EDIFICACAO_1404, CONTRATO, CONTRATANTE)],
        "caracterizacao_imovel": ap.caracterizacao_imovel(EDIFICACAO_1404, CONTRATO, CONTRATANTE),
        "ocorrencias": [],
    }


def test_ltip_html_imprime_objeto_caracterizacao_e_rnp():
    html = ltip_pipeline.renderizar_html(_contexto_ltip(), {})
    assert "inspeção técnica da unidade autônoma nº 1404" in html
    assert "Caracterização do imóvel" in html
    assert "<th>Fração ideal</th><td>0,0123</td>" in html
    assert "RNP 1012345678" in html


def test_ltip_html_sem_caracterizacao_nem_rnp_nao_imprime_os_blocos():
    contexto = _contexto_ltip()
    contexto["fiscal"]["rnp"] = "—"
    del contexto["caracterizacao_imovel"]
    html = ltip_pipeline.renderizar_html(contexto, {})
    assert "Caracterização do imóvel" not in html
    assert "RNP" not in html


def _texto_docx(caminho: Path) -> str:
    documento = Document(str(caminho))
    partes = [p.text for p in documento.paragraphs]
    for tabela in documento.tables:
        for linha in tabela.rows:
            partes.append(" | ".join(c.text for c in linha.cells))
    return "\n".join(partes)


def test_ltip_docx_imprime_objeto_caracterizacao_e_rnp(tmp_path: Path):
    destino = tmp_path / "ltip.docx"
    ltip_pipeline.gerar_docx(_contexto_ltip(), {}, destino)
    texto = _texto_docx(destino)
    assert "inspeção técnica da unidade autônoma nº 1404" in texto
    assert "Fração ideal | 0,0123" in texto
    assert "Estado de conservação | Novo" in texto
    assert "RNP 1012345678" in texto
    assert "{%" not in texto and "{{" not in texto


def test_ltip_docx_sem_caracterizacao(tmp_path: Path):
    contexto = _contexto_ltip()
    contexto["caracterizacao_imovel"] = []
    contexto["fiscal"]["rnp"] = "—"
    destino = tmp_path / "ltip.docx"
    ltip_pipeline.gerar_docx(contexto, {}, destino)
    texto = _texto_docx(destino)
    assert "Caracterização do imóvel" not in texto
    assert "RNP" not in texto


def _contexto_rfo() -> dict:
    caracterizacao = [
        item
        for item in ap.caracterizacao_imovel(EDIFICACAO_1404, CONTRATO, CONTRATANTE)
        if item["rotulo"] not in ("Empreendimento", "Endereço")
    ]
    return {
        "contrato": {"numero": "001/2026", "objeto": "Reforma", "art_fiscalizacao": "ART-1",
                     "data_inicio": "05/01/2026", "prazo_dias": 30},
        "edificacao": {"nome": "Residencial Opus", "endereco": "Rua 10", "tipologia": "residencial"},
        "caracterizacao_imovel": caracterizacao,
        "fiscal": {"nome": "Eng. Fulano", "crea": "123D-GO", "rnp": "1012345678", "email": None},
        "executores": [],
        "nbrs": [],
        "visitas": [],
        "logo_data_uri": None,
    }  # fmt: skip


def test_rfo_html_imprime_caracterizacao_e_rnp():
    env = Environment(
        loader=DictLoader(
            {
                "rfo": (rfo_pipeline.TEMPLATES_DIR / "rfo" / "rfo_template.html.j2").read_text(
                    "utf-8"
                )
            }
        ),
        autoescape=select_autoescape(["html"]),
    )
    html = env.get_template("rfo").render(**rfo_pipeline.normalizar_contexto(_contexto_rfo()))
    assert '<td class="rotulo">Unidade:</td><td>1404</td>' in html
    assert '<td class="rotulo">RNP:</td><td>1012345678</td>' in html
    assert "Empreendimento:" not in html


def test_rfo_docx_imprime_caracterizacao_e_rnp(tmp_path: Path):
    from docxtpl import DocxTemplate

    tpl = DocxTemplate(str(rfo_pipeline.TEMPLATES_DIR / "rfo" / "rfo_template.docx"))
    tpl.render(rfo_pipeline.normalizar_contexto(_contexto_rfo()), autoescape=True)
    destino = tmp_path / "rfo.docx"
    tpl.save(str(destino))
    texto = _texto_docx(destino)
    assert "Unidade: 1404" in texto
    assert "RNP: 1012345678" in texto


# --- Vistoria Residencial ---------------------------------------------------------------


def test_vistoria_residencial_usa_o_cadastro_nos_textos():
    assert texto_tipologia(EDIFICACAO_1404)[-1].startswith(
        "Tipologia segundo a Tabela 1 da ABNT NBR 12721: R16-N"
    )
    caracterizacao = texto_caracterizacao(EDIFICACAO_1404)
    assert "Unidade: 1404." in caracterizacao
    assert "Área privativa: 120,5 m²." in caracterizacao
    assert "Matrícula: 123.456." in caracterizacao
    responsavel = texto_responsavel({"nome": "Eng. Fulano", "crea": "123", "rnp": "1012345678"})
    assert (
        responsavel[0]
        == "A inspeção foi realizada pelo responsável técnico Eng. Fulano, CREA nº 123, RNP 1012345678."
    )


def test_vistoria_residencial_sem_cadastro_mantem_os_textos_antigos():
    antigo = {"tipologia": "Residencial", "sistema_construtivo": "Alvenaria"}
    assert texto_tipologia(antigo) == ["Tipologia da edificação: Residencial."]
    assert texto_caracterizacao(antigo) == ["Sistema construtivo: Alvenaria."]
