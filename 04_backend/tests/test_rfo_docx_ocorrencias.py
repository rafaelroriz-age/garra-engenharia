"""DOCX real do RFO: a `descricao` das ocorrências estruturadas chega ao documento? (R-36)

Gera o DOCX pelo caminho da emissão (`rfo_pipeline.gerar_docx`, docxtpl) com contexto
sintético e marcadores únicos, e lê o texto resultante com python-docx. Não usa banco,
rede nem WeasyPrint. Não altera template: só observa o comportamento atual.

Controle positivo: `visita.observacoes` (texto livre) deve aparecer; se não aparecer, o
teste de leitura está errado e o xfail não significa nada.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document

from app.services.report_generator import rfo_pipeline

MARCADOR_OCORRENCIA = "DESC-DOCX-UNICO-7731"
MARCADOR_OBSERVACAO = "OBS-DOCX-UNICO-4410"


def _contexto() -> dict:
    return {
        "inspecao": {"id": "00000000-0000-0000-0000-000000000002", "tipo": "RFO", "status": "em_andamento"},
        "contrato": {
            "numero": "CT-DOCX-0001",
            "tipo_servico": "Fiscalização",
            "objeto": "Impermeabilização sintética da laje",
            "data_inicio": "05/01/2026",
            "prazo_dias": 50,
            "art_fiscalizacao": "ART-DOCX-1",
            "observacoes_gerais": None,
        },
        "edificacao": {
            "nome": "Edificio Sintetico Docx",
            "endereco": "Rua Inventada, 20",
            "cep": "00000-000",
            "tipologia": "residencial",
            "sistema_construtivo": None,
            "descricao_pavimentos": None,
            "area_total_m2": None,
        },
        "fiscal": {"nome": "Eng. Fiscal Docx", "crea": "0000-YY", "email": "fiscal@exemplo.invalid", "telefone": None},
        "executores": [],
        "nbrs": [],
        "visitas": [
            {
                "id": "v1",
                "seq_numero": 1,
                "data": "06/01/2026",
                "servicos_executados": "Escarificacao do substrato",
                "observacoes": f"Infiltracao sintetica {MARCADOR_OBSERVACAO}",
                "mao_obra": [],
                "medicoes": [],
                "fotos": [],
            }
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
                "descricao": f"Descricao sintetica {MARCADOR_OCORRENCIA}",
                "fotos": [],
            }
        ],
    }


def _texto_do_docx(caminho: Path) -> str:
    """Texto de parágrafos e de células de tabela (inclusive tabelas aninhadas)."""
    documento = Document(str(caminho))
    partes: list[str] = [p.text for p in documento.paragraphs]

    def _tabelas(tabelas) -> None:
        for tabela in tabelas:
            for linha in tabela.rows:
                for celula in linha.cells:
                    partes.extend(p.text for p in celula.paragraphs)
                    _tabelas(celula.tables)

    _tabelas(documento.tables)
    return " ".join(partes)


@pytest.fixture
def texto_docx(tmp_path: Path) -> str:
    destino = tmp_path / "rfo.docx"
    rfo_pipeline.gerar_docx(_contexto(), {}, destino)
    assert destino.read_bytes()[:2] == b"PK"  # DOCX é um zip
    return _texto_do_docx(destino)


def test_docx_do_rfo_imprime_observacao_livre_da_visita(texto_docx: str) -> None:
    # Controle positivo: prova que a leitura do DOCX enxerga o texto do contexto.
    assert MARCADOR_OBSERVACAO in texto_docx


@pytest.mark.xfail(
    strict=True,
    reason="R-36: rfo_template.docx não tem laço sobre `ocorrencias` (só `visitas`, `executores`, `nbrs`); "
    "a `descricao` da Ocorrencia estruturada não chega ao DOCX.",
)
def test_docx_do_rfo_imprime_descricao_da_ocorrencia(texto_docx: str) -> None:
    assert MARCADOR_OCORRENCIA in texto_docx
