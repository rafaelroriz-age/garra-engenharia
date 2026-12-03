"""Desempate de `_chave_ordem` (LTIP/RFIP, RN-11, R-34): teste puro, sem banco."""

from __future__ import annotations

import itertools
import random

from app.services.report_generator.ltip_pipeline import _chave_ordem


def _oc(id_: str | None, seq: int | None, sub: str = "Telhado", sub_ordem: int | None = 1, **extra):
    d = {"subsistema": sub, "subsistema_ordem": sub_ordem, "seq_numero": seq, "descricao": "d", "localizacao": "l"}
    if id_ is not None:
        d["id"] = id_
    d.update(extra)
    return d


def _ids(lista):
    return [o.get("id") for o in sorted(lista, key=_chave_ordem)]


def test_mesmo_subsistema_e_seq_numero_ordem_independe_da_entrada():
    base = [_oc("c", 3), _oc("a", 3), _oc("b", 3), _oc("z", None), _oc("y", None)]
    esperado = _ids(base)
    for perm in itertools.permutations(base):
        assert _ids(list(perm)) == esperado
    assert esperado == ["y", "z", "a", "b", "c"]


def test_ordem_entre_ocorrencias_distintas_nao_muda():
    lista = [_oc("x", 2, "B", 2), _oc("y", 5, "A", 1), _oc("z", 1, "A", 1), _oc("w", 9, "C", None)]
    assert _ids(lista) == ["z", "y", "x", "w"]


def test_sem_id_usa_descricao_e_localizacao():
    base = [
        _oc(None, 1, descricao="b", localizacao="x"),
        _oc(None, 1, descricao="a", localizacao="z"),
        _oc(None, 1, descricao="a", localizacao="y"),
    ]
    rng = random.Random(0)
    esperado = [("a", "y"), ("a", "z"), ("b", "x")]
    for _ in range(10):
        rng.shuffle(base)
        ordenado = sorted(base, key=_chave_ordem)
        assert [(o["descricao"], o["localizacao"]) for o in ordenado] == esperado
