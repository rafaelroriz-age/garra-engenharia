"""Desempate por id nas listagens restantes (R-34, DEC-75).

Cada teste cria registros com o mesmo valor na coluna de ordenação (empate) e confere
que a ordem devolvida desempata por `id`. Cada cenário usa um marcador único por execução
e apaga somente o que criou.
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
from app.models import (
    Contrato,
    Edificacao,
    Inspecao,
    Responsavel,
    Usuario,
    Visita,
    VisitaMaoObra,
    VisitaMedicao,
)
from app.repositories import visita_repository

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)

TOTAL_REGISTROS = 6


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def cenario_responsaveis():
    """6 responsáveis com o mesmo nome (empate em `Responsavel.nome`)."""
    sufixo = uuid.uuid4().hex[:8]
    marcador_nome = f"Responsavel Desempate {sufixo}"

    async with _TestSessionLocal() as session:
        usuario_admin = Usuario(
            nome="Admin Ordenacao",
            email=f"admin-ordenacao-{sufixo}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte"),
            ativo=True,
        )
        session.add(usuario_admin)
        await session.commit()

        responsaveis = [Responsavel(nome=marcador_nome, tipo="sindico") for _ in range(TOTAL_REGISTROS)]
        session.add_all(responsaveis)
        await session.commit()

        cenario = {
            "admin_id": usuario_admin.id,
            "responsavel_ids": [r.id for r in responsaveis],
        }

    yield cenario

    async with _TestSessionLocal() as session:
        await session.execute(
            delete(Responsavel).where(Responsavel.id.in_(cenario["responsavel_ids"]))
        )
        await session.execute(delete(Usuario).where(Usuario.id == cenario["admin_id"]))
        await session.commit()


@pytest_asyncio.fixture
async def cenario_visita():
    """Uma visita com 6 mão de obra de mesma função e 6 medições de mesma descrição."""
    sufixo = uuid.uuid4().hex[:8]

    async with _TestSessionLocal() as session:
        fiscal = Responsavel(nome=f"Fiscal Ordenacao {sufixo}", tipo="sindico")
        contratante = Responsavel(nome=f"Contratante Ordenacao {sufixo}", tipo="sindico")
        session.add_all([fiscal, contratante])
        await session.commit()

        edificacao = Edificacao(nome=f"Ed. Ordenacao {sufixo}", endereco="Rua do Empate, 1")
        session.add(edificacao)
        await session.commit()

        contrato = Contrato(
            edificacao_id=edificacao.id,
            fiscal_id=fiscal.id,
            contratante_id=contratante.id,
            numero=f"CT-ORD-{sufixo}",
            tipo_servico=f"ORD-{sufixo}",
            status="em_andamento",
            data_inicio=date(2026, 1, 10),
        )
        session.add(contrato)
        await session.commit()

        inspecao = Inspecao(contrato_id=contrato.id, tipo="rfo", status="em_andamento")
        session.add(inspecao)
        await session.commit()

        visita = Visita(inspecao_id=inspecao.id, data=date(2026, 2, 1), seq_numero=1)
        session.add(visita)
        await session.commit()

        maos = [
            VisitaMaoObra(visita_id=visita.id, funcao=f"Pedreiro {sufixo}", quantidade=2)
            for _ in range(TOTAL_REGISTROS)
        ]
        medicoes = [
            VisitaMedicao(
                visita_id=visita.id, descricao=f"Pintura {sufixo}", quantidade=1.5, unidade="m2"
            )
            for _ in range(TOTAL_REGISTROS)
        ]
        session.add_all(maos + medicoes)
        await session.commit()

        cenario = {
            "visita_id": visita.id,
            "mao_ids": [m.id for m in maos],
            "medicao_ids": [m.id for m in medicoes],
            "inspecao_id": inspecao.id,
            "contrato_id": contrato.id,
            "edificacao_id": edificacao.id,
            "fiscal_id": fiscal.id,
            "contratante_id": contratante.id,
        }

    yield cenario

    async with _TestSessionLocal() as session:
        await session.execute(delete(VisitaMaoObra).where(VisitaMaoObra.id.in_(cenario["mao_ids"])))
        await session.execute(
            delete(VisitaMedicao).where(VisitaMedicao.id.in_(cenario["medicao_ids"]))
        )
        await session.execute(delete(Visita).where(Visita.id == cenario["visita_id"]))
        await session.execute(delete(Inspecao).where(Inspecao.id == cenario["inspecao_id"]))
        await session.execute(delete(Contrato).where(Contrato.id == cenario["contrato_id"]))
        await session.execute(delete(Edificacao).where(Edificacao.id == cenario["edificacao_id"]))
        await session.execute(
            delete(Responsavel).where(
                Responsavel.id.in_([cenario["fiscal_id"], cenario["contratante_id"]])
            )
        )
        await session.commit()


def test_listar_responsaveis_com_nome_repetido_desempata_por_id(cenario_responsaveis):
    token = create_access_token(subject=str(cenario_responsaveis["admin_id"]))

    response = client.get("/api/v1/responsaveis", params={"tipo": "sindico"}, headers=_auth_header(token))

    assert response.status_code == 200, response.text
    ids_criados = {str(i) for i in cenario_responsaveis["responsavel_ids"]}
    ids = [item["id"] for item in response.json() if item["id"] in ids_criados]
    assert len(ids) == TOTAL_REGISTROS, "registros omitidos na listagem de responsáveis"
    assert ids == sorted(ids), "desempate por id deve deixar a ordem crescente de id"


async def test_list_mao_obra_com_funcao_repetida_desempata_por_id(cenario_visita):
    async with _TestSessionLocal() as session:
        itens = await visita_repository.list_mao_obra(session, cenario_visita["visita_id"])

    ids = [str(item.id) for item in itens]
    assert set(ids) == {str(i) for i in cenario_visita["mao_ids"]}
    assert ids == sorted(ids), "desempate por id deve deixar a ordem crescente de id"


async def test_list_medicoes_com_descricao_repetida_desempata_por_id(cenario_visita):
    async with _TestSessionLocal() as session:
        itens = await visita_repository.list_medicoes(session, cenario_visita["visita_id"])

    ids = [str(item.id) for item in itens]
    assert set(ids) == {str(i) for i in cenario_visita["medicao_ids"]}
    assert ids == sorted(ids), "desempate por id deve deixar a ordem crescente de id"
