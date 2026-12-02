"""Pontuação GUT = Gravidade x Urgência x Tendência (cliente: AGENTS_CLIENTE §6/§7, GT179).

Regra única, usada pela API de ocorrências e pelo pipeline do LTIP (DEC-33). Só calcula;
a faixa 1..5 é imposta na entrada da API (`schemas/ocorrencia.py`), não aqui.
"""
from __future__ import annotations

from typing import Any


def calcular_pontuacao_gut(gravidade: Any, urgencia: Any, tendencia: Any) -> int | float | None:
    """G x U x T, ou `None` se alguma das três notas faltar. `12.0` vira `12`."""
    if gravidade is None or urgencia is None or tendencia is None:
        return None
    produto = gravidade * urgencia * tendencia
    if isinstance(produto, float) and produto.is_integer():
        return int(produto)
    return produto
