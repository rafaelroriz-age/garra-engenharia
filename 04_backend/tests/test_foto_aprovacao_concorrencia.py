"""Trava de linha entre aprovar e remover uma foto (R-30).

Duas sessões independentes (conexões próprias) e storage falso; usa só o PostgreSQL de
`05_infra/docker-compose.yml`. `lock_timeout` e `asyncio.wait_for` impedem a suíte de travar.
"""
import asyncio
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.errors import DomainError, NotFoundError
from app.models import Foto, Usuario
from app.repositories import foto_repository
from app.services import foto_service

TEMPO_LIMITE_S = 15

engine = create_async_engine(
    get_settings().database_url,
    poolclass=NullPool,
    connect_args={"timeout": 10, "server_settings": {"lock_timeout": "10000"}},
)
Sessao = async_sessionmaker(bind=engine, expire_on_commit=False)


class _StorageFalso:
    def __init__(self) -> None:
        self.removidas: list[str] = []

    def delete(self, key: str) -> None:
        self.removidas.append(key)


@pytest_asyncio.fixture
async def cenario():
    """Auditor, auxiliar e uma foto com sugestão em rascunho; apaga só o que criou."""
    auditor, auxiliar = (
        Usuario(
            id=uuid.uuid4(), nome=f"Trava {role}", email=f"trava-{uuid.uuid4().hex}@example.com",
            senha_hash="x", role=role,
        )
        for role in ("auditor", "auxiliar")
    )
    foto = Foto(
        id=uuid.uuid4(), storage_key=f"fotos/{uuid.uuid4()}.png", origem="upload",
        legenda_ia_sugerida="Fissura no revestimento.", status_validacao_ia="rascunho",
    )
    async with Sessao() as db:
        db.add_all([auditor, auxiliar, foto])
        await db.commit()
    try:
        yield auditor, auxiliar, foto
    finally:
        async with Sessao() as db:
            await db.execute(delete(Foto).where(Foto.id == foto.id))
            await db.execute(delete(Usuario).where(Usuario.id.in_([auditor.id, auxiliar.id])))
            await db.commit()


def _pausar(monkeypatch, nome: str) -> tuple[asyncio.Event, asyncio.Event]:
    """Pausa `foto_repository.<nome>` antes do commit, com a transação (e a trava) aberta."""
    chegou, liberar = asyncio.Event(), asyncio.Event()
    original = getattr(foto_repository, nome)

    async def pausado(*args, **kwargs):
        chegou.set()
        await liberar.wait()
        return await original(*args, **kwargs)

    monkeypatch.setattr(foto_repository, nome, pausado)
    return chegou, liberar


async def _pid(db) -> int:
    return (await db.execute(text("SELECT pg_backend_pid()"))).scalar_one()


async def _esperar_bloqueio(pid: int, tarefa: asyncio.Task) -> None:
    """Só retorna quando o PostgreSQL mostra a conexão `pid` esperando uma trava."""

    async def consultar() -> None:
        consulta = text("SELECT wait_event_type FROM pg_stat_activity WHERE pid = :pid")
        while True:
            assert not tarefa.done(), "a segunda transação terminou sem esperar a trava"
            async with Sessao() as db:
                tipo = (await db.execute(consulta, {"pid": pid})).scalar_one_or_none()
            if tipo == "Lock":
                return
            await asyncio.sleep(0.05)

    await asyncio.wait_for(consultar(), TEMPO_LIMITE_S)


async def _encerrar(*tarefas: asyncio.Task | None) -> None:
    """Cancela o que sobrou, para as sessões fecharem (e soltarem a trava) antes da limpeza."""
    pendentes = [t for t in tarefas if t is not None]
    for tarefa in pendentes:
        tarefa.cancel()
    await asyncio.gather(*pendentes, return_exceptions=True)


async def _ler(foto_id: uuid.UUID) -> Foto | None:
    async with Sessao() as db:
        return await db.get(Foto, foto_id)


def _aprovar(db, foto_id, usuario):
    return foto_service.atualizar(db, foto_id, {"aprovar_legenda_ia": True}, usuario=usuario)


@pytest.mark.asyncio
async def test_remocao_espera_a_aprovacao_e_recusa_o_auxiliar(cenario, monkeypatch):
    auditor, auxiliar, foto = cenario
    storage = _StorageFalso()
    chegou, liberar = _pausar(monkeypatch, "update")
    aprovacao = remocao = None
    async with Sessao() as db_a, Sessao() as db_b:
        try:
            aprovacao = asyncio.create_task(_aprovar(db_a, foto.id, auditor))
            await asyncio.wait_for(chegou.wait(), TEMPO_LIMITE_S)
            pid_b = await _pid(db_b)
            remocao = asyncio.create_task(foto_service.remover(db_b, foto.id, storage, usuario=auxiliar))
            await _esperar_bloqueio(pid_b, remocao)
            liberar.set()
            await asyncio.wait_for(aprovacao, TEMPO_LIMITE_S)
            with pytest.raises(DomainError) as erro:
                await asyncio.wait_for(remocao, TEMPO_LIMITE_S)
        finally:
            await _encerrar(aprovacao, remocao)

    assert erro.value.status_code == 403
    assert storage.removidas == []
    assert (await _ler(foto.id)).status_validacao_ia == "aprovada"


@pytest.mark.asyncio
async def test_aprovacao_espera_a_remocao_e_recebe_nao_encontrada(cenario, monkeypatch):
    auditor, auxiliar, foto = cenario
    storage = _StorageFalso()
    chegou, liberar = _pausar(monkeypatch, "delete")
    remocao = aprovacao = None
    async with Sessao() as db_a, Sessao() as db_b:
        try:
            remocao = asyncio.create_task(foto_service.remover(db_a, foto.id, storage, usuario=auxiliar))
            await asyncio.wait_for(chegou.wait(), TEMPO_LIMITE_S)
            pid_b = await _pid(db_b)
            aprovacao = asyncio.create_task(_aprovar(db_b, foto.id, auditor))
            await _esperar_bloqueio(pid_b, aprovacao)
            liberar.set()
            await asyncio.wait_for(remocao, TEMPO_LIMITE_S)
            with pytest.raises(NotFoundError):
                await asyncio.wait_for(aprovacao, TEMPO_LIMITE_S)
        finally:
            await _encerrar(remocao, aprovacao)

    assert storage.removidas == [foto.storage_key]
    assert await _ler(foto.id) is None


@pytest.mark.asyncio
async def test_remocao_rele_foto_ja_carregada_na_sessao(cenario):
    auditor, auxiliar, foto = cenario
    storage = _StorageFalso()
    async with Sessao() as db_a, Sessao() as db_b:
        carregada = await foto_repository.get_by_id(db_b, foto.id)
        assert carregada.status_validacao_ia == "rascunho"
        await asyncio.wait_for(_aprovar(db_a, foto.id, auditor), TEMPO_LIMITE_S)
        with pytest.raises(DomainError) as erro:
            await asyncio.wait_for(
                foto_service.remover(db_b, foto.id, storage, usuario=auxiliar), TEMPO_LIMITE_S
            )
        assert carregada.status_validacao_ia == "aprovada"

    assert erro.value.status_code == 403
    assert storage.removidas == []


@pytest.mark.asyncio
async def test_atualizacao_rele_foto_ja_carregada_na_sessao(cenario):
    """Sem reler, a edição na sessão antiga não veria a aprovação e não a invalidaria (DEC-42 B)."""
    auditor, auxiliar, foto = cenario
    async with Sessao() as db_a, Sessao() as db_b:
        carregada = await foto_repository.get_by_id(db_b, foto.id)
        assert carregada.status_validacao_ia == "rascunho"
        await asyncio.wait_for(_aprovar(db_a, foto.id, auditor), TEMPO_LIMITE_S)
        await asyncio.wait_for(
            foto_service.atualizar(db_b, foto.id, {"legenda": "Outro texto."}, usuario=auxiliar),
            TEMPO_LIMITE_S,
        )

    gravada = await _ler(foto.id)
    assert gravada.legenda == "Outro texto."
    assert (gravada.status_validacao_ia, gravada.aprovado_por_id, gravada.aprovado_em) == ("rascunho", None, None)
