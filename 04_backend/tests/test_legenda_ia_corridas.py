"""Corridas de `gerar_legenda_ia` com aprovação e remoção concorrentes (T149; DEC-42 B).

O cliente falso age em outra sessão (conexão própria) enquanto o "provedor" responde. O
`lock_timeout` faz o teste falhar se a geração segurar trava de linha durante a chamada externa.
Usa só o PostgreSQL de `05_infra/docker-compose.yml`; storage falso, modo texto.
"""
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.errors import DomainError, NotFoundError
from app.models import ChamadaIA, Foto, PromptIA, Usuario
from app.services import foto_service, prompt_ia_service
from app.services.legenda_ia import FakeLegendaIAClient, telemetria

engine = create_async_engine(
    get_settings().database_url,
    poolclass=NullPool,
    connect_args={"timeout": 10, "server_settings": {"lock_timeout": "5000"}},
)
Sessao = async_sessionmaker(bind=engine, expire_on_commit=False)


class _StorageFalso:
    def delete(self, key: str) -> None:
        pass


class _ClienteConcorrente(FakeLegendaIAClient):
    """Executa `durante()` (outra sessão) antes de responder; `falhar` simula erro do provedor."""

    enviar_imagem = False

    def __init__(self, durante=None, *, falhar: bool = False) -> None:
        super().__init__()
        self.durante = durante
        self.falhar = falhar

    async def gerar_legenda(self, contexto, prompt, imagem=None):
        if self.durante is not None:
            await self.durante()
        if self.falhar:
            raise DomainError("fora do ar", type_suffix="provedor-ia-indisponivel", status_code=502)
        return await super().gerar_legenda(contexto, prompt, imagem)


@pytest_asyncio.fixture
async def cenario(monkeypatch):
    """Prompt ativo próprio, auditor e foto com sugestão em rascunho; apaga só o que criou."""
    nome = f"teste-t149-{uuid.uuid4().hex[:12]}"
    monkeypatch.setattr(foto_service, "PROMPT_LEGENDA_IA_NOME", nome)
    auditor = Usuario(
        id=uuid.uuid4(), nome="Auditor corrida", email=f"corrida-{uuid.uuid4().hex}@example.com",
        senha_hash="x", role="auditor",
    )
    foto = Foto(
        id=uuid.uuid4(), storage_key=f"fotos/{uuid.uuid4()}.png", origem="upload", legenda="Texto do card.",
        legenda_bruta=f"fissura {nome}", legenda_ia_sugerida="Sugestão anterior.",
        status_validacao_ia="rascunho",
    )
    async with Sessao() as db:
        db.add_all([auditor, foto])
        await db.commit()
        prompt = await prompt_ia_service.criar_versao(db, nome=nome, conteudo="Prompt de teste das corridas.")
        await prompt_ia_service.ativar(db, prompt.id)
    try:
        yield auditor, foto, prompt
    finally:
        async with Sessao() as db:
            await db.execute(delete(ChamadaIA).where(ChamadaIA.prompt_ia_id == prompt.id))
            await db.execute(delete(Foto).where(Foto.id == foto.id))
            await db.execute(delete(PromptIA).where(PromptIA.nome == nome))
            await db.execute(delete(Usuario).where(Usuario.id == auditor.id))
            await db.commit()


def _aprovacao(auditor, foto):
    async def aprovar():
        async with Sessao() as db:
            await foto_service.atualizar(
                db, foto.id, {"aprovar_legenda_ia": True, "legenda": "Aprovada na corrida."}, usuario=auditor
            )

    return aprovar


def _remocao(auditor, foto):
    async def remover():
        async with Sessao() as db:
            await foto_service.remover(db, foto.id, _StorageFalso(), usuario=auditor)

    return remover


async def _gerar(foto, cliente) -> Foto:
    async with Sessao() as db:
        return await foto_service.gerar_legenda_ia(db, foto.id, _StorageFalso(), cliente, {})


async def _ler(foto_id) -> Foto | None:
    async with Sessao() as db:
        return await db.get(Foto, foto_id)


async def _chamadas(prompt) -> list[ChamadaIA]:
    async with Sessao() as db:
        consulta = select(ChamadaIA).where(ChamadaIA.prompt_ia_id == prompt.id).order_by(ChamadaIA.criado_em)
        return list((await db.execute(consulta)).scalars())


def _assert_rascunho_com_legenda_aprovada(foto: Foto) -> None:
    assert (foto.status_validacao_ia, foto.aprovado_por_id, foto.aprovado_em) == ("rascunho", None, None)
    assert foto.legenda == "Aprovada na corrida."  # a geração nunca altera `legenda`
    assert foto.legenda_ia_sugerida != "Sugestão anterior."


@pytest.mark.asyncio
async def test_aprovacao_durante_a_geracao_termina_em_rascunho(cenario):
    auditor, foto, prompt = cenario

    devolvida = await _gerar(foto, _ClienteConcorrente(_aprovacao(auditor, foto)))

    _assert_rascunho_com_legenda_aprovada(devolvida)
    _assert_rascunho_com_legenda_aprovada(await _ler(foto.id))
    assert [(c.sucesso, c.foto_id) for c in await _chamadas(prompt)] == [(True, foto.id)]


@pytest.mark.asyncio
async def test_aprovacao_durante_o_acerto_de_cache_termina_em_rascunho(cenario, monkeypatch):
    auditor, foto, prompt = cenario
    await _gerar(foto, _ClienteConcorrente())  # popula o cache
    _depois_do_cache(monkeypatch, _aprovacao(auditor, foto))

    async with Sessao() as db:  # a sugestão anterior agora é a do cache: só o status importa aqui
        devolvida = await foto_service.gerar_legenda_ia(db, foto.id, _StorageFalso(), _ClienteConcorrente(), {})

    assert (devolvida.status_validacao_ia, devolvida.aprovado_por_id, devolvida.aprovado_em) == (
        "rascunho", None, None,
    )
    assert devolvida.legenda == "Aprovada na corrida."
    assert [c.origem for c in await _chamadas(prompt)] == ["api", "cache_local"]


def _depois_do_cache(monkeypatch, acao) -> None:
    original = telemetria.buscar_em_cache

    async def buscar(*args, **kwargs):
        resultado = await original(*args, **kwargs)
        assert resultado is not None, "o teste exige acerto de cache"
        await acao()
        return resultado

    monkeypatch.setattr(telemetria, "buscar_em_cache", buscar)


def _assert_nao_encontrada(erro: pytest.ExceptionInfo) -> None:
    assert erro.value.status_code == 404
    assert erro.value.type_suffix == "foto-nao-encontrada"


@pytest.mark.asyncio
async def test_remocao_durante_a_geracao_responde_404_e_guarda_a_chamada(cenario):
    auditor, foto, prompt = cenario

    with pytest.raises(NotFoundError) as erro:
        await _gerar(foto, _ClienteConcorrente(_remocao(auditor, foto)))

    _assert_nao_encontrada(erro)
    assert await _ler(foto.id) is None
    [chamada] = await _chamadas(prompt)
    assert (chamada.origem, chamada.sucesso, chamada.foto_id) == ("api", True, None)
    assert chamada.resposta["legenda_sugerida"]


@pytest.mark.asyncio
async def test_falha_do_provedor_apos_remocao_responde_404_e_guarda_o_erro(cenario):
    auditor, foto, prompt = cenario

    with pytest.raises(NotFoundError) as erro:
        await _gerar(foto, _ClienteConcorrente(_remocao(auditor, foto), falhar=True))

    _assert_nao_encontrada(erro)
    [chamada] = await _chamadas(prompt)
    assert (chamada.sucesso, chamada.erro_tipo, chamada.foto_id) == (False, "provedor-ia-indisponivel", None)


@pytest.mark.asyncio
async def test_falha_do_provedor_sem_remocao_mantem_o_erro_e_o_vinculo(cenario):
    _, foto, prompt = cenario

    with pytest.raises(DomainError) as erro:
        await _gerar(foto, _ClienteConcorrente(falhar=True))

    assert erro.value.status_code == 502
    assert [(c.sucesso, c.foto_id) for c in await _chamadas(prompt)] == [(False, foto.id)]


@pytest.mark.asyncio
async def test_remocao_durante_o_acerto_de_cache_responde_404(cenario, monkeypatch):
    auditor, foto, prompt = cenario
    await _gerar(foto, _ClienteConcorrente())  # popula o cache
    _depois_do_cache(monkeypatch, _remocao(auditor, foto))

    with pytest.raises(NotFoundError) as erro:
        await _gerar(foto, _ClienteConcorrente())

    _assert_nao_encontrada(erro)
    # A remoção também zera o `foto_id` da primeira chamada (FK `SET NULL`).
    assert [(c.origem, c.foto_id) for c in await _chamadas(prompt)] == [("api", None), ("cache_local", None)]
