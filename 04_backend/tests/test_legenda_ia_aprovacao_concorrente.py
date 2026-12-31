# ruff: noqa: F811, F401
"""Controle otimista na aprovação da legenda IA (T144; DEC-42; R-30).

O cliente envia em `versao_lida` o que viu (`legenda`, `legenda_ia_gerada_em`). Com a linha já
travada em `foto_service.atualizar`, divergência = 409 `legenda-ia-desatualizada` e nada é gravado.

Parte HTTP reaproveita as fixtures de `test_legenda_ia_endpoints.py` (PostgreSQL e MinIO). A parte
concorrente usa conexões próprias e storage nenhum, nos moldes de `test_foto_aprovacao_concorrencia.py`.
"""
import asyncio
import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.errors import ConflictError
from app.models import Foto, Usuario
from app.services import foto_service
from tests.test_foto_aprovacao_concorrencia import _encerrar, _esperar_bloqueio, _pausar, _pid
from tests.test_legenda_ia_endpoints import (  # fixtures e helpers reaproveitados
    _gerar,
    _headers,
    _nova_foto,
    _put,
    client,
    criar_foto,
    fake_ia,
    nome_prompt,
    prompt_ativo,
    usuarios,
    vinculos,
)

TEMPO_LIMITE_S = 15


def _ler_http(foto_id, usuario_id):
    resposta = client.get(f"/api/v1/fotos/{foto_id}", headers=_headers(usuario_id))
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def _gravado(corpo: dict) -> dict:
    """Só o que está no banco: `url_publica` é assinada a cada leitura (T195)."""
    return {campo: valor for campo, valor in corpo.items() if campo != "url_publica"}


def _versao(corpo: dict) -> dict:
    return {"legenda": corpo["legenda"], "legenda_ia_gerada_em": corpo["legenda_ia_gerada_em"]}


def _aprovar(foto_id, usuario_id, versao, legenda="Fissura revisada pelo auditor."):
    return _put(foto_id, usuario_id, {"aprovar_legenda_ia": True, "legenda": legenda, "versao_lida": versao})


def _assert_409(resposta):
    assert resposta.status_code == 409, resposta.text
    assert resposta.headers["content-type"].startswith("application/problem+json")
    assert resposta.json()["type"].endswith("/legenda-ia-desatualizada")


# --- HTTP ----------------------------------------------------------------------------------------


def test_get_foto_devolve_a_versao_atual(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _nova_foto(criar_foto)
    gerada = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"}).json()

    lida = _ler_http(foto_id, usuarios["auditor"])

    assert lida["id"] == str(foto_id)
    assert lida["legenda_ia_gerada_em"] == gerada["legenda_ia_gerada_em"]
    assert client.get(f"/api/v1/fotos/{uuid.uuid4()}", headers=_headers(usuarios["auditor"])).status_code == 404
    assert client.get(f"/api/v1/fotos/{foto_id}", headers=_headers(usuarios["cliente"])).status_code == 403


def test_aprovar_com_versao_atual_aprova(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _nova_foto(criar_foto)
    gerada = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"}).json()

    resposta = _aprovar(foto_id, usuarios["auditor"], _versao(gerada))

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["status_validacao_ia"] == "aprovada"
    assert resposta.json()["legenda"] == "Fissura revisada pelo auditor."


def test_sugestao_regerada_depois_da_leitura_retorna_409_e_nao_grava(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _nova_foto(criar_foto)
    vista = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"}).json()
    # Outra aba/usuário regera a sugestão depois que o auditor abriu o painel.
    regerada = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura no pilar"}).json()
    assert regerada["legenda_ia_gerada_em"] != vista["legenda_ia_gerada_em"]

    _assert_409(_aprovar(foto_id, usuarios["auditor"], _versao(vista)))

    atual = _ler_http(foto_id, usuarios["auditor"])
    assert _gravado(atual) == _gravado(regerada)  # nada gravado
    assert atual["status_validacao_ia"] == "rascunho" and atual["aprovado_por_id"] is None


def test_legenda_editada_depois_da_leitura_retorna_409_e_nao_grava(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _nova_foto(criar_foto)
    vista = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"}).json()
    editada = _put(foto_id, usuarios["auxiliar"], {"legenda": "Texto editado em outra aba."}).json()

    _assert_409(_aprovar(foto_id, usuarios["auditor"], _versao(vista)))

    assert _gravado(_ler_http(foto_id, usuarios["auditor"])) == _gravado(editada)


def test_aprovacao_concorrente_pelo_outro_auditor_com_outro_texto_retorna_409(
    usuarios, prompt_ativo, fake_ia, criar_foto
):
    foto_id = _nova_foto(criar_foto)
    vista = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"}).json()
    primeira = _aprovar(foto_id, usuarios["auditor"], _versao(vista), legenda="Primeiro texto aprovado.")
    assert primeira.status_code == 200, primeira.text

    _assert_409(_aprovar(foto_id, usuarios["auditor"], _versao(vista), legenda="Segundo texto."))

    assert _ler_http(foto_id, usuarios["auditor"])["legenda"] == "Primeiro texto aprovado."


def test_legenda_null_e_vazia_sao_equivalentes(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _nova_foto(criar_foto, legenda=None)
    gerada = _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"}).json()
    assert gerada["legenda"] is None

    resposta = _aprovar(foto_id, usuarios["auditor"], {**_versao(gerada), "legenda": ""})

    assert resposta.status_code == 200, resposta.text


def test_sem_versao_lida_aprova_como_antes(usuarios, prompt_ativo, fake_ia, criar_foto):
    """Limitação aceita: cliente antigo, sem o marcador, segue com «última escrita vence»."""
    foto_id = _nova_foto(criar_foto)
    _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"})
    _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura no pilar"})

    resposta = _put(foto_id, usuarios["auditor"], {"aprovar_legenda_ia": True, "legenda": "Sem marcador."})

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["status_validacao_ia"] == "aprovada"


def test_versao_lida_sem_aprovar_e_ignorada(usuarios, prompt_ativo, fake_ia, criar_foto):
    foto_id = _nova_foto(criar_foto)
    _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"})
    vencida = {"legenda": "outra", "legenda_ia_gerada_em": "2020-01-01T00:00:00Z"}

    resposta = _put(foto_id, usuarios["auxiliar"], {"legenda": "Edição comum.", "versao_lida": vencida})

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["legenda"] == "Edição comum."


def test_conflito_vem_antes_das_demais_recusas_de_aprovacao(usuarios, prompt_ativo, fake_ia, criar_foto):
    """O auxiliar continua recebendo 403 antes de qualquer conferência de versão (DEC-42 A)."""
    foto_id = _nova_foto(criar_foto)
    _gerar(foto_id, usuarios["auxiliar"], {"legenda_bruta": "fissura"})
    vencida = {"legenda": "outra", "legenda_ia_gerada_em": "2020-01-01T00:00:00Z"}

    assert _aprovar(foto_id, usuarios["auxiliar"], vencida).status_code == 403
    _assert_409(_aprovar(foto_id, usuarios["auditor"], vencida))


# --- Concorrência real: a conferência usa a linha lida sob a trava -----------------------------

engine = create_async_engine(
    get_settings().database_url,
    poolclass=NullPool,
    connect_args={"timeout": 10, "server_settings": {"lock_timeout": "10000"}},
)
Sessao = async_sessionmaker(bind=engine, expire_on_commit=False)

GERADA_EM = datetime(2026, 11, 25, 12, 0, tzinfo=UTC)


@pytest.fixture
def cenario():
    """Auditor e uma foto com sugestão em rascunho; apaga só o que criou.

    Síncrono, com `asyncio.run` (como `_nova_foto`): neste arquivo convivem testes com `TestClient`,
    e testes `async` do pytest-asyncio perdiam o event loop depois deles.
    """
    auditor = Usuario(
        id=uuid.uuid4(), nome="Otimista auditor", email=f"otimista-{uuid.uuid4().hex}@example.com",
        senha_hash="x", role="auditor",
    )
    foto = Foto(
        id=uuid.uuid4(), storage_key=f"fotos/{uuid.uuid4()}.png", origem="upload", legenda="",
        legenda_ia_sugerida="Fissura no revestimento.", status_validacao_ia="rascunho",
        legenda_ia_gerada_em=GERADA_EM,
    )

    async def criar():
        async with Sessao() as db:
            db.add_all([auditor, foto])
            await db.commit()

    async def apagar():
        async with Sessao() as db:
            await db.execute(delete(Foto).where(Foto.id == foto.id))
            await db.execute(delete(Usuario).where(Usuario.id == auditor.id))
            await db.commit()

    asyncio.run(criar())
    try:
        yield auditor, foto
    finally:
        asyncio.run(apagar())


async def _ler(foto_id: uuid.UUID) -> Foto:
    async with Sessao() as db:
        return await db.get(Foto, foto_id)


async def _editar_legenda(db, foto_id, legenda):
    return await foto_service.atualizar(db, foto_id, {"legenda": legenda})


def test_aprovacao_que_espera_a_edicao_concorrente_recebe_409(cenario, monkeypatch):
    """A edição trava a linha primeiro; a aprovação (com a versão de antes) espera, relê e recusa."""
    auditor, foto = cenario
    versao = {"legenda": "", "legenda_ia_gerada_em": GERADA_EM}

    async def cenario_concorrente():
        chegou, liberar = _pausar(monkeypatch, "update")
        edicao = aprovacao = None
        async with Sessao() as db_a, Sessao() as db_b:
            try:
                edicao = asyncio.create_task(_editar_legenda(db_a, foto.id, "Editada em outra aba."))
                await asyncio.wait_for(chegou.wait(), TEMPO_LIMITE_S)
                pid_b = await _pid(db_b)
                aprovacao = asyncio.create_task(
                    foto_service.atualizar(
                        db_b, foto.id,
                        {"aprovar_legenda_ia": True, "legenda": "Aprovada sobre a versão antiga.",
                         "versao_lida": versao},
                        usuario=auditor,
                    )
                )
                await _esperar_bloqueio(pid_b, aprovacao)
                liberar.set()
                await asyncio.wait_for(edicao, TEMPO_LIMITE_S)
                with pytest.raises(ConflictError) as erro:
                    await asyncio.wait_for(aprovacao, TEMPO_LIMITE_S)
            finally:
                await _encerrar(edicao, aprovacao)
        return erro.value, await _ler(foto.id)

    erro, atual = asyncio.run(cenario_concorrente())

    assert erro.status_code == 409 and erro.type_suffix == "legenda-ia-desatualizada"
    assert atual.legenda == "Editada em outra aba."
    assert atual.status_validacao_ia == "rascunho" and atual.aprovado_por_id is None


def test_versao_com_instante_em_outro_fuso_e_a_mesma(cenario):
    auditor, foto = cenario
    mesmo_instante = GERADA_EM.astimezone(timezone(timedelta(hours=-3)))

    async def aprovar():
        async with Sessao() as db:
            return await foto_service.atualizar(
                db, foto.id,
                {"aprovar_legenda_ia": True, "versao_lida": {"legenda": None, "legenda_ia_gerada_em": mesmo_instante}},
                usuario=auditor,
            )

    assert asyncio.run(aprovar()).status_validacao_ia == "aprovada"
