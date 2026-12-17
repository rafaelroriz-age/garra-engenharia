"""Tokens de acesso pessoais com escopo `leitura` (GT183).

Cobre: auditor cria (valor completo uma única vez), lista sem segredo e revoga; o token passa em
GET que o dono já acessaria e recebe 403 em POST/PUT/DELETE; revogado, expirado, malformado,
com segredo errado ou de dono inativo recebem 401; auxiliar não cria token; token de cliente só
alcança `/portal/*` (herda o perfil do dono).
"""
import hashlib
import uuid
from datetime import UTC, datetime, timedelta

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Responsavel, TokenAcesso, Usuario

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


async def _criar_usuario(session, *, role: str, ativo: bool = True) -> Usuario:
    usuario = Usuario(
        nome=f"Usuário {role}",
        email=f"gt183-{role}-{uuid.uuid4()}@garra.com",
        senha_hash=hash_password("senha-forte-123"),
        ativo=ativo,
        role=role,
    )
    session.add(usuario)
    await session.commit()
    await session.refresh(usuario)
    return usuario


@pytest_asyncio.fixture
async def usuarios():
    """Auditor, auxiliar, cliente (com responsável vinculado) e um auditor inativo."""
    async with _TestSessionLocal() as session:
        auditor = await _criar_usuario(session, role="auditor")
        auxiliar = await _criar_usuario(session, role="auxiliar")
        cliente = await _criar_usuario(session, role="cliente")
        inativo = await _criar_usuario(session, role="auditor")
        responsavel = Responsavel(nome="Contratante GT183", tipo="sindico", usuario_id=cliente.id)
        session.add(responsavel)
        await session.commit()
        await session.refresh(responsavel)

        yield {"auditor": auditor, "auxiliar": auxiliar, "cliente": cliente, "inativo": inativo}

        ids = [auditor.id, auxiliar.id, cliente.id, inativo.id]
        await session.execute(delete(TokenAcesso).where(TokenAcesso.usuario_id.in_(ids)))
        await session.execute(delete(Responsavel).where(Responsavel.id == responsavel.id))
        await session.execute(delete(Usuario).where(Usuario.id.in_(ids)))
        await session.commit()


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _jwt(usuario: Usuario) -> dict[str, str]:
    return _bearer(create_access_token(subject=str(usuario.id)))


def _criar_token(auditor: Usuario, dono: Usuario, **extra) -> dict:
    resposta = client.post(
        "/api/v1/tokens",
        json={"usuario_id": str(dono.id), "nome": "Integração Claude", **extra},
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


async def _registro(token_id: str) -> TokenAcesso:
    async with _TestSessionLocal() as session:
        return await session.scalar(select(TokenAcesso).where(TokenAcesso.id == uuid.UUID(token_id)))


async def test_auditor_cria_token_e_segredo_aparece_uma_unica_vez(usuarios):
    auditor = usuarios["auditor"]
    criado = _criar_token(auditor, auditor)

    valor = criado["token"]
    assert valor.startswith(f"garra_pat_{criado['prefixo']}_")
    assert len(criado["prefixo"]) == 8
    assert criado["escopo"] == "leitura"
    assert criado["revogado_em"] is None
    assert "hash" not in criado

    # Só o SHA-256 do segredo vai para o banco.
    segredo = valor[len("garra_pat_") + 9:]
    registro = await _registro(criado["id"])
    assert registro.hash == hashlib.sha256(segredo.encode()).hexdigest()
    assert segredo not in registro.hash

    listados = client.get(
        "/api/v1/tokens", params={"usuario_id": str(auditor.id)}, headers=_jwt(auditor)
    ).json()
    assert [t["id"] for t in listados] == [criado["id"]]
    assert "token" not in listados[0]
    assert "hash" not in listados[0]
    assert segredo not in str(listados)


async def test_token_de_leitura_passa_em_get_e_herda_perfil_do_dono(usuarios):
    auditor = usuarios["auditor"]
    criado = _criar_token(auditor, auditor)

    me = client.get("/api/v1/auth/me", headers=_bearer(criado["token"]))
    assert me.status_code == 200
    assert me.json()["id"] == str(auditor.id)
    assert me.json()["role"] == "auditor"

    assert client.get("/api/v1/edificacoes", headers=_bearer(criado["token"])).status_code == 200
    assert (await _registro(criado["id"])).ultimo_uso_em is not None


async def test_token_de_leitura_recusa_post_put_delete_com_403(usuarios):
    auditor = usuarios["auditor"]
    headers = _bearer(_criar_token(auditor, auditor)["token"])
    qualquer_id = uuid.uuid4()

    respostas = [
        client.post("/api/v1/edificacoes", json={"nome": "X", "endereco": "Y"}, headers=headers),
        client.put(f"/api/v1/edificacoes/{qualquer_id}", json={"nome": "X"}, headers=headers),
        client.delete(f"/api/v1/ocorrencias/{qualquer_id}", headers=headers),
        client.post("/api/v1/tokens", json={"usuario_id": str(auditor.id), "nome": "outro"}, headers=headers),
    ]
    for resposta in respostas:
        assert resposta.status_code == 403, resposta.text
        corpo = resposta.json()
        assert corpo["type"].endswith("/escopo-insuficiente")
        assert "só de leitura" in corpo["detail"]


async def test_token_revogado_recebe_401(usuarios):
    auditor = usuarios["auditor"]
    criado = _criar_token(auditor, auditor)
    assert client.get("/api/v1/auth/me", headers=_bearer(criado["token"])).status_code == 200

    revogado = client.post(f"/api/v1/tokens/{criado['id']}/revogar", headers=_jwt(auditor))
    assert revogado.status_code == 200
    assert revogado.json()["revogado_em"] is not None

    # Revogar de novo não muda a data da primeira revogação.
    de_novo = client.post(f"/api/v1/tokens/{criado['id']}/revogar", headers=_jwt(auditor))
    assert de_novo.json()["revogado_em"] == revogado.json()["revogado_em"]

    resposta = client.get("/api/v1/auth/me", headers=_bearer(criado["token"]))
    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


async def test_token_expirado_recebe_401(usuarios):
    auditor = usuarios["auditor"]
    criado = _criar_token(auditor, auditor, expira_em=(datetime.now(UTC) + timedelta(hours=1)).isoformat())
    assert client.get("/api/v1/auth/me", headers=_bearer(criado["token"])).status_code == 200

    async with _TestSessionLocal() as session:
        await session.execute(
            update(TokenAcesso)
            .where(TokenAcesso.id == uuid.UUID(criado["id"]))
            .values(expira_em=datetime.now(UTC) - timedelta(seconds=1))
        )
        await session.commit()

    assert client.get("/api/v1/auth/me", headers=_bearer(criado["token"])).status_code == 401


async def test_expiracao_no_passado_e_recusada_na_criacao(usuarios):
    auditor = usuarios["auditor"]
    resposta = client.post(
        "/api/v1/tokens",
        json={
            "usuario_id": str(auditor.id),
            "nome": "vencido",
            "expira_em": (datetime.now(UTC) - timedelta(minutes=1)).isoformat(),
        },
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 422
    assert resposta.json()["type"].endswith("/expiracao-invalida")


async def test_token_malformado_ou_com_segredo_errado_recebe_401(usuarios):
    auditor = usuarios["auditor"]
    criado = _criar_token(auditor, auditor)
    valor = criado["token"]
    adulterado = valor[:-1] + ("A" if valor[-1] != "A" else "B")

    for token in (adulterado, "garra_pat_", "garra_pat_ZZZZZZZZ_segredo", f"garra_pat_{criado['prefixo']}"):
        assert client.get("/api/v1/auth/me", headers=_bearer(token)).status_code == 401, token


async def test_token_de_usuario_inativo_recebe_401(usuarios):
    auditor, inativo = usuarios["auditor"], usuarios["inativo"]
    criado = _criar_token(auditor, inativo)

    async with _TestSessionLocal() as session:
        await session.execute(update(Usuario).where(Usuario.id == inativo.id).values(ativo=False))
        await session.commit()

    assert client.get("/api/v1/auth/me", headers=_bearer(criado["token"])).status_code == 401


async def test_auxiliar_nao_cria_nem_lista_token(usuarios):
    auxiliar = usuarios["auxiliar"]

    criar = client.post(
        "/api/v1/tokens", json={"usuario_id": str(auxiliar.id), "nome": "meu"}, headers=_jwt(auxiliar)
    )
    assert criar.status_code == 403
    assert criar.json()["type"].endswith("/acesso-negado")

    listar = client.get("/api/v1/tokens", headers=_jwt(auxiliar))
    assert listar.status_code == 403


async def test_token_de_cliente_so_acessa_portal(usuarios):
    auditor, cliente = usuarios["auditor"], usuarios["cliente"]
    headers = _bearer(_criar_token(auditor, cliente)["token"])

    assert client.get("/api/v1/portal/edificacoes", headers=headers).status_code == 200

    for rota in ("/api/v1/edificacoes", "/api/v1/contratos", "/api/v1/tokens"):
        resposta = client.get(rota, headers=headers)
        assert resposta.status_code == 403, rota
        assert resposta.json()["type"].endswith("/acesso-negado")


async def test_token_de_escrita_altera_dados_mas_nao_gerencia_tokens(usuarios):
    auditor = usuarios["auditor"]
    criado = _criar_token(auditor, auditor, escopo="escrita")
    assert criado["escopo"] == "escrita"
    headers = _bearer(criado["token"])

    # escrita passa: o erro (se houver) é de validação/negócio, nunca de escopo
    resposta = client.put(f"/api/v1/edificacoes/{uuid.uuid4()}", json={"nome": "X", "endereco": "Y"}, headers=headers)
    assert resposta.status_code == 404, resposta.text

    # mas não cria nem revoga tokens
    for resposta in (
        client.post("/api/v1/tokens", json={"usuario_id": str(auditor.id), "nome": "filho"}, headers=headers),
        client.post(f"/api/v1/tokens/{criado['id']}/revogar", headers=headers),
    ):
        assert resposta.status_code == 403, resposta.text
        assert resposta.json()["type"].endswith("/escopo-insuficiente")


async def test_escopo_desconhecido_e_recusado_na_criacao(usuarios):
    auditor = usuarios["auditor"]
    resposta = client.post(
        "/api/v1/tokens",
        json={"usuario_id": str(auditor.id), "nome": "x", "escopo": "admin"},
        headers=_jwt(auditor),
    )
    assert resposta.status_code == 422
