"""GUT inteiro de 1 a 5 e `pontuacao_gut` na leitura (GT179; cliente AGENTS §6/§7, A-50/A-56).

Não cobre a prioridade derivada do CMM (RN-04) nem a ordenação: dependem da Garra.
"""
import uuid

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete, or_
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
    Ocorrencia,
    Responsavel,
    SistemaPredial,
    Usuario,
)

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


@pytest_asyncio.fixture
async def auth():
    email = f"gut-{uuid.uuid4()}@garra-engenharia.com.br"
    async with _TestSessionLocal() as session:
        usuario = Usuario(nome="Teste GT179", email=email, senha_hash=hash_password("senha-forte"), ativo=True)
        session.add(usuario)
        await session.commit()
        await session.refresh(usuario)
        usuario_id = usuario.id
    yield {"Authorization": f"Bearer {create_access_token(subject=str(usuario_id))}"}
    async with _TestSessionLocal() as session:
        await session.execute(
            delete(Ocorrencia).where(
                or_(
                    Ocorrencia.criado_por_id == usuario_id,
                    Ocorrencia.prioridade_ajustada_por_id == usuario_id,
                )
            )
        )
        await session.execute(delete(Usuario).where(Usuario.id == usuario_id))
        await session.commit()


@pytest_asyncio.fixture
async def ctx(db_session):
    marcador = uuid.uuid4()
    edificacao = Edificacao(nome=f"Ed. GT179 {marcador}", endereco="Rua do GUT, 179")
    fiscal = Responsavel(nome="Eng. Fiscal GT179", tipo="fiscal", crea="179179-GO")
    db_session.add_all([edificacao, fiscal])
    await db_session.commit()
    await db_session.refresh(edificacao)
    await db_session.refresh(fiscal)
    contrato = Contrato(
        edificacao_id=edificacao.id,
        fiscal_id=fiscal.id,
        numero=f"CT-GT179-{marcador}",
        tipo_servico="RFO",
        status="EM_ANDAMENTO",
        art_fiscalizacao="ART-179",
    )
    db_session.add(contrato)
    await db_session.commit()
    await db_session.refresh(contrato)
    inspecao = Inspecao(contrato_id=contrato.id, tipo="RFO", status="EM_ANDAMENTO")
    sistema = SistemaPredial(nome=f"Sistema GT179 {marcador}", ordem=179)
    db_session.add_all([inspecao, sistema])
    await db_session.commit()
    await db_session.refresh(inspecao)
    await db_session.refresh(sistema)

    yield {"inspecao": inspecao, "sistema": sistema}

    await db_session.execute(delete(Ocorrencia).where(Ocorrencia.inspecao_id == inspecao.id))
    for obj in (inspecao, contrato, fiscal, sistema, edificacao):
        await db_session.delete(obj)
    await db_session.commit()


def _payload(ctx, **extra):
    base = {
        "inspecao_id": str(ctx["inspecao"].id),
        "sistema_id": str(ctx["sistema"].id),
        "situacao": "NAO_CONFORME",
        "classificacao": "ANOMALIA",
        "tipo_anomalia": "Fissura",
        "grau_risco": "MEDIO",
    }
    base.update(extra)
    return base


def _criar(ctx, auth, **extra):
    return client.post(
        f"/api/v1/inspecoes/{ctx['inspecao'].id}/ocorrencias", json=_payload(ctx, **extra), headers=auth
    )


def test_cria_com_gut_valido_e_calcula_pontuacao(ctx, auth):
    r = _criar(ctx, auth, gut_gravidade=5, gut_urgencia=4, gut_tendencia=3)
    assert r.status_code == 201, r.text
    corpo = r.json()
    assert (corpo["gut_gravidade"], corpo["gut_urgencia"], corpo["gut_tendencia"]) == (5, 4, 3)
    assert corpo["pontuacao_gut"] == 60
    lido = client.get(f"/api/v1/ocorrencias/{corpo['id']}", headers=auth).json()
    assert lido["pontuacao_gut"] == 60


def test_float_inteiro_e_aceito_como_inteiro(ctx, auth):
    r = _criar(ctx, auth, gut_gravidade=2.0, gut_urgencia=2.0, gut_tendencia=1.0)
    assert r.status_code == 201, r.text
    assert r.json()["pontuacao_gut"] == 4


def test_sem_notas_ou_incompleto_nao_tem_pontuacao(ctx, auth):
    assert _criar(ctx, auth).json()["pontuacao_gut"] is None
    r = _criar(ctx, auth, gut_gravidade=3, gut_urgencia=3, gut_tendencia=None)
    assert r.status_code == 201
    assert r.json()["pontuacao_gut"] is None


@pytest.mark.parametrize("campo", ["gut_gravidade", "gut_urgencia", "gut_tendencia"])
@pytest.mark.parametrize("valor", [0, 6, -1, 2.5, 4.99, "3", True])
def test_valor_invalido_e_rejeitado_com_problem_details(ctx, auth, campo, valor):
    r = _criar(ctx, auth, **{campo: valor})
    assert r.status_code == 422, r.text
    corpo = r.json()
    assert any(e["field"] == campo and "GUT" in e["message"] for e in corpo["errors"]), corpo


def test_pontuacao_gut_nao_e_aceita_na_entrada(ctx, auth):
    r = _criar(ctx, auth, gut_gravidade=2, gut_urgencia=2, gut_tendencia=2, pontuacao_gut=999)
    assert r.status_code == 201, r.text
    assert r.json()["pontuacao_gut"] == 8


def test_atualizacao_valida_a_faixa_e_recalcula(ctx, auth):
    criada = _criar(ctx, auth, gut_gravidade=1, gut_urgencia=1, gut_tendencia=1).json()
    url = f"/api/v1/ocorrencias/{criada['id']}"
    r = client.put(url, json=_payload(ctx, gut_gravidade=3, gut_urgencia=3, gut_tendencia=3), headers=auth)
    assert r.status_code == 200, r.text
    assert r.json()["pontuacao_gut"] == 27
    ruim = client.put(url, json=_payload(ctx, gut_gravidade=7, gut_urgencia=3, gut_tendencia=3), headers=auth)
    assert ruim.status_code == 422
    assert client.get(url, headers=auth).json()["pontuacao_gut"] == 27
