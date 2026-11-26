"""Desempate por id nas listagens paginadas (R-34).

Edificações com o mesmo nome e contratos com o mesmo número são ordenados
por coluna não única; sem `id` como segundo critério, o banco pode repetir
ou omitir registros entre páginas. Cada teste cria o próprio cenário com um
marcador único por execução e apaga somente o que criou.
"""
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

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)

TOTAL_REGISTROS = 8


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def cenario_desempate():
    """8 edificações com o mesmo nome e 8 contratos com o mesmo número.

    Os contratos têm `tipo_servico` com marcador único (filtro exato na listagem
    de contratos) e todos estão vinculados ao mesmo contratante do portal.
    """
    sufixo = uuid.uuid4().hex[:8]
    marcador_nome = f"Ed. Desempate {sufixo}"
    marcador_tipo = f"DESEMPATE-{sufixo}"
    numero_repetido = f"CT-DESEMPATE-{sufixo}"

    async with _TestSessionLocal() as session:
        usuario_admin = Usuario(
            nome="Admin Desempate",
            email=f"admin-desempate-{sufixo}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte"),
            ativo=True,
        )
        usuario_cliente = Usuario(
            nome="Cliente Desempate",
            email=f"cliente-desempate-{sufixo}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte-123"),
            ativo=True,
            role="cliente",
        )
        session.add_all([usuario_admin, usuario_cliente])
        await session.commit()

        fiscal = Responsavel(nome=f"Fiscal Desempate {sufixo}", tipo="sindico")
        contratante = Responsavel(
            nome=f"Contratante Desempate {sufixo}", tipo="sindico", usuario_id=usuario_cliente.id
        )
        session.add_all([fiscal, contratante])
        await session.commit()

        edificacoes = [
            Edificacao(nome=marcador_nome, endereco=f"Rua do Desempate, {i}") for i in range(TOTAL_REGISTROS)
        ]
        session.add_all(edificacoes)
        await session.commit()

        contratos = [
            Contrato(
                edificacao_id=edificacao.id,
                fiscal_id=fiscal.id,
                contratante_id=contratante.id,
                numero=numero_repetido,
                tipo_servico=marcador_tipo,
                status="em_andamento",
                data_inicio=date(2026, 1, 10),
            )
            for edificacao in edificacoes
        ]
        session.add_all(contratos)
        await session.commit()

        cenario = {
            "admin_id": usuario_admin.id,
            "cliente_id": usuario_cliente.id,
            "fiscal_id": fiscal.id,
            "contratante_id": contratante.id,
            "edificacao_ids": [e.id for e in edificacoes],
            "contrato_ids": [c.id for c in contratos],
            "marcador_nome": marcador_nome,
            "marcador_tipo": marcador_tipo,
        }

    yield cenario

    async with _TestSessionLocal() as session:
        await session.execute(delete(Contrato).where(Contrato.id.in_(cenario["contrato_ids"])))
        await session.execute(delete(Edificacao).where(Edificacao.id.in_(cenario["edificacao_ids"])))
        await session.execute(
            delete(Responsavel).where(Responsavel.id.in_([cenario["fiscal_id"], cenario["contratante_id"]]))
        )
        await session.execute(
            delete(Usuario).where(Usuario.id.in_([cenario["admin_id"], cenario["cliente_id"]]))
        )
        await session.commit()


def _percorrer_paginas(caminho: str, params: dict, headers: dict) -> tuple[list[str], int]:
    """Percorre todas as páginas com page_size=1 e devolve (ids na ordem recebida, total)."""
    ids: list[str] = []
    total = None
    pagina = 1
    while True:
        response = client.get(caminho, params={**params, "page": pagina, "page_size": 1}, headers=headers)
        assert response.status_code == 200, response.text
        corpo = response.json()
        total = corpo["total"]
        ids.extend(item["id"] for item in corpo["items"])
        if not corpo["items"] or pagina >= total:
            break
        pagina += 1
    return ids, total


def test_listar_edificacoes_com_nome_repetido_percorre_sem_repetir_nem_omitir(cenario_desempate):
    token = create_access_token(subject=str(cenario_desempate["admin_id"]))

    ids, total = _percorrer_paginas(
        "/api/v1/edificacoes", {"nome": cenario_desempate["marcador_nome"]}, _auth_header(token)
    )

    esperados = {str(i) for i in cenario_desempate["edificacao_ids"]}
    assert total == TOTAL_REGISTROS
    assert len(ids) == TOTAL_REGISTROS, "registros repetidos ou omitidos entre páginas"
    assert len(set(ids)) == TOTAL_REGISTROS, "registro repetido entre páginas"
    assert set(ids) == esperados
    assert ids == sorted(ids), "desempate por id deve deixar a ordem crescente de id"


def test_listar_contratos_com_numero_repetido_percorre_sem_repetir_nem_omitir(cenario_desempate):
    token = create_access_token(subject=str(cenario_desempate["admin_id"]))

    ids, total = _percorrer_paginas(
        "/api/v1/contratos", {"tipo_servico": cenario_desempate["marcador_tipo"]}, _auth_header(token)
    )

    esperados = {str(i) for i in cenario_desempate["contrato_ids"]}
    assert total == TOTAL_REGISTROS
    assert len(ids) == TOTAL_REGISTROS, "registros repetidos ou omitidos entre páginas"
    assert len(set(ids)) == TOTAL_REGISTROS, "registro repetido entre páginas"
    assert set(ids) == esperados
    assert ids == sorted(ids), "desempate por id deve deixar a ordem crescente de id"


def test_portal_listar_edificacoes_com_nome_repetido_ordena_por_id(cenario_desempate):
    token = create_access_token(subject=str(cenario_desempate["cliente_id"]))

    response = client.get("/api/v1/portal/edificacoes", headers=_auth_header(token))

    assert response.status_code == 200, response.text
    ids = [item["id"] for item in response.json()]
    esperados = {str(i) for i in cenario_desempate["edificacao_ids"]}
    assert len(ids) == TOTAL_REGISTROS, "registros repetidos ou omitidos na listagem do portal"
    assert len(set(ids)) == TOTAL_REGISTROS
    assert set(ids) == esperados
    assert ids == sorted(ids), "desempate por id deve deixar a ordem crescente de id"
