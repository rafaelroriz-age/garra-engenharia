"""Limite de requisições autenticadas por usuário e por token pessoal (GT184).

Cobre: 429 RFC 7807 com `Retry-After`; usuários diferentes não se afetam; token pessoal e JWT
do mesmo usuário contam em separado; `API_RATE_LIMIT_REQUISICOES=0` desliga o limite.
"""
import uuid

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import resetar_requisicoes
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import TokenAcesso, Usuario

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)

LIMITE = 3
URL = "/api/v1/auth/me"


@pytest.fixture(autouse=True)
def limite_baixo(monkeypatch):
    # Instância atual, não `_settings`: outros testes limpam o cache de `get_settings`.
    settings = get_settings()
    monkeypatch.setattr(settings, "api_rate_limit_requisicoes", LIMITE)
    monkeypatch.setattr(settings, "api_rate_limit_janela_segundos", 60)
    resetar_requisicoes()
    yield
    resetar_requisicoes()


async def _criar_auditor(session) -> Usuario:
    usuario = Usuario(
        nome="Auditor GT184",
        email=f"gt184-{uuid.uuid4()}@garra.com",
        senha_hash=hash_password("senha-forte-123"),
        ativo=True,
        role="auditor",
    )
    session.add(usuario)
    await session.commit()
    await session.refresh(usuario)
    return usuario


@pytest_asyncio.fixture
async def usuarios():
    async with _TestSessionLocal() as session:
        a = await _criar_auditor(session)
        b = await _criar_auditor(session)
        yield a, b
        ids = [a.id, b.id]
        await session.execute(delete(TokenAcesso).where(TokenAcesso.usuario_id.in_(ids)))
        await session.execute(delete(Usuario).where(Usuario.id.in_(ids)))
        await session.commit()


def _jwt(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}


def _criar_token(auditor: Usuario) -> dict[str, str]:
    # A criação conta no JWT do auditor; o contador é zerado em seguida.
    resposta = client.post(
        "/api/v1/tokens",
        json={"usuario_id": str(auditor.id), "nome": "GT184"},
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 201, resposta.text
    resetar_requisicoes()
    return {"Authorization": f"Bearer {resposta.json()['token']}"}


def _esgotar(headers: dict[str, str]) -> None:
    for _ in range(LIMITE):
        assert client.get(URL, headers=headers).status_code == 200


async def test_excedido_devolve_429_rfc7807_com_retry_after(usuarios):
    a, _ = usuarios
    headers = _jwt(a)
    _esgotar(headers)

    resposta = client.get(URL, headers=headers)

    assert resposta.status_code == 429
    espera = int(resposta.headers["Retry-After"])
    assert 1 <= espera <= 60
    corpo = resposta.json()
    assert corpo["status"] == 429
    assert corpo["type"].endswith("limite-requisicoes-excedido")
    assert "Limite de requisições excedido" in corpo["title"]
    assert str(espera) in corpo["detail"]


async def test_usuarios_diferentes_nao_se_afetam(usuarios):
    a, b = usuarios
    _esgotar(_jwt(a))
    assert client.get(URL, headers=_jwt(a)).status_code == 429
    assert client.get(URL, headers=_jwt(b)).status_code == 200


async def test_token_pessoal_e_jwt_do_mesmo_usuario_contam_separados(usuarios):
    a, _ = usuarios
    pat = _criar_token(a)

    _esgotar(pat)
    assert client.get(URL, headers=pat).status_code == 429
    # O JWT do mesmo dono ainda tem a cota inteira.
    _esgotar(_jwt(a))
    assert client.get(URL, headers=_jwt(a)).status_code == 429


async def test_limite_zero_desliga(usuarios, monkeypatch):
    a, _ = usuarios
    monkeypatch.setattr(get_settings(), "api_rate_limit_requisicoes", 0)
    for _ in range(LIMITE * 3):
        assert client.get(URL, headers=_jwt(a)).status_code == 200
