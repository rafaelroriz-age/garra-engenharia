"""Portal não expõe contato do local nem orientações de acesso (GT175, LGPD)."""
import uuid
from datetime import date

import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Contrato, Edificacao, Responsavel, Usuario
from app.schemas import EdificacaoRead
from app.schemas.portal_edificacao import PortalEdificacaoRead

CAMPOS_INTERNOS = {"contato_local_nome", "contato_local_telefone", "orientacoes_acesso"}

_test_engine = create_async_engine(get_settings().database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


def _auth(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}


@pytest_asyncio.fixture
async def cenario():
    sufixo = uuid.uuid4().hex[:8]
    async with _TestSessionLocal() as session:
        cliente = Usuario(
            nome="Cliente Priv",
            email=f"cli-priv-{sufixo}@garra.com",
            senha_hash=hash_password("senha-forte-123"),
            ativo=True,
            role="cliente",
        )
        auditor = Usuario(
            nome="Auditor Priv",
            email=f"aud-priv-{sufixo}@garra.com",
            senha_hash=hash_password("senha-forte-123"),
            ativo=True,
            role="auditor",
        )
        session.add_all([cliente, auditor])
        await session.commit()
        resp = Responsavel(nome="Contratante Priv", tipo="sindico", usuario_id=cliente.id)
        session.add(resp)
        await session.commit()
        edificacao = Edificacao(
            nome=f"Ed. Priv {sufixo}",
            endereco="Rua Privada",
            bairro="Centro",
            contato_local_nome="Zelador João",
            contato_local_telefone="62 99999-0000",
            orientacoes_acesso="Portaria lateral, falar com o zelador.",
        )
        session.add(edificacao)
        await session.commit()
        contrato = Contrato(
            edificacao_id=edificacao.id,
            fiscal_id=resp.id,
            contratante_id=resp.id,
            numero=f"CT-PRIV-{sufixo}",
            tipo_servico="ltip",
            status="em_andamento",
            data_inicio=date(2026, 1, 10),
        )
        session.add(contrato)
        await session.commit()
        yield {"cliente": cliente, "auditor": auditor, "edificacao_id": edificacao.id}
        await session.execute(delete(Contrato).where(Contrato.id == contrato.id))
        await session.execute(delete(Edificacao).where(Edificacao.id == edificacao.id))
        await session.execute(delete(Responsavel).where(Responsavel.id == resp.id))
        await session.execute(delete(Usuario).where(Usuario.id.in_([cliente.id, auditor.id])))
        await session.commit()


def test_portal_nao_expoe_contato_local_nem_orientacoes(cenario):
    response = client.get("/api/v1/portal/edificacoes", headers=_auth(cenario["cliente"]))

    assert response.status_code == 200
    itens = response.json()
    assert len(itens) == 1
    assert itens[0]["id"] == str(cenario["edificacao_id"])
    assert itens[0]["bairro"] == "Centro"
    assert not CAMPOS_INTERNOS & itens[0].keys()
    assert "Zelador" not in response.text and "99999" not in response.text


def test_rota_interna_continua_devolvendo_contato_local(cenario):
    response = client.get(
        f"/api/v1/edificacoes/{cenario['edificacao_id']}", headers=_auth(cenario["auditor"])
    )

    assert response.status_code == 200
    body = response.json()
    assert body["contato_local_nome"] == "Zelador João"
    assert body["contato_local_telefone"] == "62 99999-0000"
    assert body["orientacoes_acesso"].startswith("Portaria lateral")


def test_schema_do_portal_e_subconjunto_explicito_de_edificacao_read():
    portal = set(PortalEdificacaoRead.model_fields)
    interno = set(EdificacaoRead.model_fields)
    assert portal <= interno
    assert interno - portal == CAMPOS_INTERNOS
