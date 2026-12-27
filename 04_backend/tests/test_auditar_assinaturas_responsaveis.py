"""Auditoria das assinaturas de responsáveis (T188, DEC-64). Storage falso; banco PostgreSQL real."""
import json
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import delete

from app.models import Responsavel
from app.scripts import auditar_assinaturas_responsaveis as auditoria
from tests.conftest import TestSessionLocal

VALIDA = f"fotos/{uuid.uuid4()}.png"
AUSENTE = f"fotos/{uuid.uuid4()}.png"
FORA_DO_PADRAO = "assinaturas/antiga.png"


class _StorageFalso:
    """Só tem `exists`: qualquer escrita ou exclusão falharia com AttributeError."""

    def __init__(self, existentes: set[str]):
        self._existentes = existentes

    def exists(self, chave: str) -> bool:
        return chave in self._existentes


class _StorageForaDoAr:
    def exists(self, chave: str) -> bool:
        raise ConnectionError("storage fora do ar")


@pytest_asyncio.fixture
async def responsaveis():
    """Id por chave; `None` é o responsável sem assinatura."""
    async with TestSessionLocal() as session:
        criados = {
            chave: Responsavel(nome="Responsável T188", tipo="fiscal", assinatura_storage_key=chave)
            for chave in (VALIDA, AUSENTE, FORA_DO_PADRAO, None)
        }
        session.add_all(criados.values())
        await session.commit()
        ids = {chave: str(r.id) for chave, r in criados.items()}
    yield ids
    async with TestSessionLocal() as session:
        await session.execute(delete(Responsavel).where(Responsavel.id.in_([uuid.UUID(i) for i in ids.values()])))
        await session.commit()


def test_classifica_os_quatro_casos_e_sai_com_1(responsaveis, capsys):
    assert auditoria.main(["--json"], storage=_StorageFalso({VALIDA})) == 1

    situacao = {item["id"]: item["situacao"] for item in json.loads(capsys.readouterr().out)}
    assert situacao[responsaveis[VALIDA]] == auditoria.OK
    assert situacao[responsaveis[AUSENTE]] == auditoria.INEXISTENTE
    assert situacao[responsaveis[FORA_DO_PADRAO]] == auditoria.FORMATO_INVALIDO
    assert responsaveis[None] not in situacao


def test_texto_lista_so_os_problemas(responsaveis, capsys):
    auditoria.main([], storage=_StorageFalso({VALIDA}))

    saida = capsys.readouterr().out
    assert responsaveis[AUSENTE] in saida and responsaveis[FORA_DO_PADRAO] in saida
    assert responsaveis[VALIDA] not in saida


def test_sem_problema_sai_com_0(monkeypatch, capsys):
    async def so_valida():
        return [("1", "Fiscal", VALIDA)]

    monkeypatch.setattr(auditoria, "consultar_assinaturas", so_valida)
    assert auditoria.main([], storage=_StorageFalso({VALIDA})) == 0
    assert "ok: 1" in capsys.readouterr().out


def test_storage_fora_do_ar_nao_vira_inexistente():
    with pytest.raises(ConnectionError):
        auditoria.auditar([("1", "Fiscal", VALIDA)], _StorageForaDoAr())
