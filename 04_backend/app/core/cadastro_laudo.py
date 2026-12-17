"""Catálogos do cadastro do imóvel para o laudo (reunião de alinhamento com o cliente, 2026-12).

- Tipologias da Tabela 1 da ABNT NBR 12721 (projetos-padrão do CUB): o laudo cita o código
  (ex.: "R16-N") na apresentação do imóvel.
- Objeto da vistoria: unidade autônoma (apartamento, sala), área comum ou a edificação toda.
- Estado de conservação: escala de Heidecke, usada na caracterização do imóvel.
- Nível de inspeção: 1, 2 ou 3 (ABNT NBR 16747).

Os catálogos são fixos (vêm de norma) e saem pela API em `GET /api/v1/gabarito/cadastro-laudo`,
para o front montar os selects sem repetir a lista.
"""
from typing import Literal

TipologiaGrupo = Literal["residencial", "comercial", "industrial"]

# (código, descrição, grupo) — Tabela 1 da NBR 12721 (projetos-padrão).
TIPOLOGIAS_NBR12721: tuple[tuple[str, str, TipologiaGrupo], ...] = (
    ("R1-B", "Residência unifamiliar, padrão baixo", "residencial"),
    ("R1-N", "Residência unifamiliar, padrão normal", "residencial"),
    ("R1-A", "Residência unifamiliar, padrão alto", "residencial"),
    ("RP1Q", "Residência popular", "residencial"),
    ("PIS", "Projeto de interesse social", "residencial"),
    ("PP-4-B", "Prédio popular (térreo e 3 pavimentos-tipo), padrão baixo", "residencial"),
    ("PP-4-N", "Prédio popular (térreo e 3 pavimentos-tipo), padrão normal", "residencial"),
    ("R8-B", "Residência multifamiliar (térreo e 7 pavimentos-tipo), padrão baixo", "residencial"),
    ("R8-N", "Residência multifamiliar (térreo e 7 pavimentos-tipo), padrão normal", "residencial"),
    ("R8-A", "Residência multifamiliar (térreo e 7 pavimentos-tipo), padrão alto", "residencial"),
    ("R16-N", "Residência multifamiliar (térreo e 15 pavimentos-tipo), padrão normal", "residencial"),
    ("R16-A", "Residência multifamiliar (térreo e 15 pavimentos-tipo), padrão alto", "residencial"),
    ("CAL-8-N", "Comercial andar livre (térreo e 7 pavimentos), padrão normal", "comercial"),
    ("CAL-8-A", "Comercial andar livre (térreo e 7 pavimentos), padrão alto", "comercial"),
    ("CSL-8-N", "Comercial salas e lojas (térreo e 7 pavimentos), padrão normal", "comercial"),
    ("CSL-8-A", "Comercial salas e lojas (térreo e 7 pavimentos), padrão alto", "comercial"),
    ("CSL-16-N", "Comercial salas e lojas (térreo e 15 pavimentos), padrão normal", "comercial"),
    ("CSL-16-A", "Comercial salas e lojas (térreo e 15 pavimentos), padrão alto", "comercial"),
    ("GI", "Galpão industrial", "industrial"),
)
CODIGOS_TIPOLOGIA_NBR12721 = frozenset(codigo for codigo, _d, _g in TIPOLOGIAS_NBR12721)

OBJETOS_VISTORIA: tuple[tuple[str, str], ...] = (
    ("unidade_autonoma", "Unidade autônoma (apartamento, casa, sala, loja)"),
    ("area_comum", "Área comum do condomínio"),
    ("edificacao_completa", "Edificação completa"),
)
CODIGOS_OBJETO_VISTORIA = frozenset(codigo for codigo, _d in OBJETOS_VISTORIA)

ESTADOS_CONSERVACAO: tuple[str, ...] = (
    "Novo",
    "Entre novo e regular",
    "Regular",
    "Entre regular e reparos simples",
    "Reparos simples",
    "Entre reparos simples e importantes",
    "Reparos importantes",
    "Entre reparos importantes e sem valor",
    "Sem valor",
)

NIVEIS_INSPECAO: tuple[tuple[int, str], ...] = (
    (1, "Nível 1: edificação de baixa complexidade, inspeção visual"),
    (2, "Nível 2: média complexidade, com equipe multidisciplinar"),
    (3, "Nível 3: alta complexidade, com ensaios e equipe multidisciplinar"),
)
