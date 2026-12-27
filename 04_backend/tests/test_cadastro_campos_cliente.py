"""Campos de cadastro pedidos pelo cliente (GT175, AGENTS_CLIENTE.md §6).

- Edificação (local do serviço): bairro, ano de construção, nº de pavimentos e de unidades, área do
  terreno, contato no local e orientações de acesso.
- Contrato: data de assinatura e valor (Numeric(14,2), número no JSON).
- Responsável/contratante: endereço e representante legal.

Cobre criação e leitura, PUT sem os campos (preserva), PUT com `null` (zera), texto vazio → `None`,
validações (422, RFC 7807) e contratante inexistente recusado. Cada execução usa um marcador único
e apaga só o que criou.
"""
import uuid
from datetime import date

import pytest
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
    ContratoExecutor,
    ContratoNbr,
    Edificacao,
    Inspecao,
    Responsavel,
    Usuario,
)

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)

MARCA = f"GT175-{uuid.uuid4().hex[:8]}"
ENDERECO = "Rua Fictícia, 100, Setor Teste, Goiânia-GO"

CAMPOS_LOCAL = {
    "bairro": "Setor Fictício",
    "ano_construcao": 1998,
    "numero_pavimentos": 12,
    "numero_unidades": 48,
    "area_terreno_m2": 1250.5,
    "contato_local_nome": "Zelador Fictício",
    "contato_local_telefone": "(62) 90000-0000",
    "orientacoes_acesso": "Portaria pela rua lateral; visitas de 8h às 17h.",
}
CAMPOS_CONTRATANTE = {
    "endereco": "Av. Fictícia, 200, Goiânia-GO",
    "representante_legal": "Síndico Fictício",
    "representante_legal_cargo": "Síndico",
    "representante_legal_cpf": "000.000.000-00",
}


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


@pytest_asyncio.fixture
async def auth_headers():
    async with _TestSessionLocal() as session:
        usuario = Usuario(
            nome=f"Auditor {MARCA}",
            email=f"{MARCA.lower()}-{uuid.uuid4().hex[:6]}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte-123"),
            ativo=True,
            role="auditor",
        )
        session.add(usuario)
        await session.commit()
        usuario_id = usuario.id
    yield {"Authorization": f"Bearer {create_access_token(subject=str(usuario_id))}"}
    async with _TestSessionLocal() as session:
        await session.execute(delete(Usuario).where(Usuario.id == usuario_id))
        await session.commit()


@pytest_asyncio.fixture
async def criados():
    """Ids criados pela API no teste; apagados ao final, filhos antes dos pais."""
    ids: dict[str, list[uuid.UUID]] = {"edificacoes": [], "responsaveis": [], "contratos": []}
    yield ids
    async with _TestSessionLocal() as session:
        if ids["contratos"]:
            for modelo in (Inspecao, ContratoExecutor, ContratoNbr):
                await session.execute(delete(modelo).where(modelo.contrato_id.in_(ids["contratos"])))
            await session.execute(delete(Contrato).where(Contrato.id.in_(ids["contratos"])))
        if ids["edificacoes"]:
            await session.execute(delete(Edificacao).where(Edificacao.id.in_(ids["edificacoes"])))
        if ids["responsaveis"]:
            await session.execute(delete(Responsavel).where(Responsavel.id.in_(ids["responsaveis"])))
        await session.commit()


def _post(client, headers, criados, chave, url, corpo):
    resposta = client.post(url, json=corpo, headers=headers)
    if resposta.status_code == 201:
        criados[chave].append(uuid.UUID(resposta.json()["id"]))
    return resposta


def _edificacao(client, headers, criados, **extra):
    corpo = {"nome": f"Ed. {MARCA} {uuid.uuid4().hex[:6]}", "endereco": ENDERECO, **extra}
    return _post(client, headers, criados, "edificacoes", "/api/v1/edificacoes", corpo)


def _responsavel(client, headers, criados, tipo="contratante", **extra):
    corpo = {"nome": f"{tipo} {MARCA}", "tipo": tipo, **extra}
    return _post(client, headers, criados, "responsaveis", "/api/v1/responsaveis", corpo)


@pytest.fixture
def cenario_contrato(client, auth_headers, criados):
    """Edificação, fiscal, executora e contratante criados pela API para os testes de Contrato."""

    def _id(resposta):
        assert resposta.status_code == 201, resposta.text
        return resposta.json()["id"]

    return {
        "edificacao_id": _id(_edificacao(client, auth_headers, criados)),
        "fiscal_id": _id(_responsavel(client, auth_headers, criados, tipo="fiscal")),
        "executora_id": _id(_responsavel(client, auth_headers, criados, tipo="responsavel_legal")),
        "contratante_id": _id(_responsavel(client, auth_headers, criados, **CAMPOS_CONTRATANTE)),
    }


def _payload_contrato(cenario, **extra):
    corpo = {
        "edificacao_id": cenario["edificacao_id"],
        "fiscal_id": cenario["fiscal_id"],
        "contratante_id": cenario["contratante_id"],
        "numero": f"CT-{MARCA}-{uuid.uuid4().hex[:6]}",
        "tipo_servico": "RFO",
        "art_fiscalizacao": "ART-FISC-GT175",
        "executores": [
            {
                "responsavel_legal_id": cenario["executora_id"],
                "razao_social": "Executora Fictícia Ltda",
                "cnpj": "00.000.000/0001-00",
                "art_execucao": "ART-EXEC-GT175",
            }
        ],
        "nbrs": [],
        **extra,
    }
    return corpo


def _contrato(client, headers, criados, corpo):
    return _post(client, headers, criados, "contratos", "/api/v1/contratos", corpo)


def _assert_422(resposta):
    assert resposta.status_code == 422, resposta.text
    assert resposta.headers["content-type"].startswith("application/problem+json")


# --- Edificação -----------------------------------------------------------------------


def test_edificacao_cria_e_le_campos_do_local(client, auth_headers, criados):
    resposta = _edificacao(client, auth_headers, criados, **CAMPOS_LOCAL)
    assert resposta.status_code == 201, resposta.text
    assert {k: resposta.json()[k] for k in CAMPOS_LOCAL} == CAMPOS_LOCAL

    detalhe = client.get(f"/api/v1/edificacoes/{resposta.json()['id']}", headers=auth_headers)
    assert detalhe.status_code == 200
    assert {k: detalhe.json()[k] for k in CAMPOS_LOCAL} == CAMPOS_LOCAL


def test_edificacao_sem_campos_novos_continua_valida(client, auth_headers, criados):
    resposta = _edificacao(client, auth_headers, criados)
    assert resposta.status_code == 201, resposta.text
    assert all(resposta.json()[k] is None for k in CAMPOS_LOCAL)


def test_edificacao_texto_vazio_vira_none_e_apara(client, auth_headers, criados):
    resposta = _edificacao(
        client, auth_headers, criados, bairro="   ", contato_local_nome="", orientacoes_acesso="  Portaria  "
    )
    assert resposta.status_code == 201, resposta.text
    corpo = resposta.json()
    assert (corpo["bairro"], corpo["contato_local_nome"]) == (None, None)
    assert corpo["orientacoes_acesso"] == "Portaria"


def test_edificacao_put_sem_campos_preserva(client, auth_headers, criados):
    edificacao_id = _edificacao(client, auth_headers, criados, **CAMPOS_LOCAL).json()["id"]

    resposta = client.put(
        f"/api/v1/edificacoes/{edificacao_id}",
        json={"nome": f"Ed. {MARCA} renomeada", "endereco": ENDERECO},
        headers=auth_headers,
    )
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["nome"] == f"Ed. {MARCA} renomeada"
    assert {k: resposta.json()[k] for k in CAMPOS_LOCAL} == CAMPOS_LOCAL


def test_edificacao_put_com_null_zera(client, auth_headers, criados):
    edificacao_id = _edificacao(client, auth_headers, criados, **CAMPOS_LOCAL).json()["id"]

    resposta = client.put(
        f"/api/v1/edificacoes/{edificacao_id}",
        json={"nome": f"Ed. {MARCA}", "endereco": ENDERECO, **dict.fromkeys(CAMPOS_LOCAL)},
        headers=auth_headers,
    )
    assert resposta.status_code == 200, resposta.text
    assert all(resposta.json()[k] is None for k in CAMPOS_LOCAL)


def test_edificacao_put_altera_so_o_campo_enviado(client, auth_headers, criados):
    edificacao_id = _edificacao(client, auth_headers, criados, **CAMPOS_LOCAL).json()["id"]

    resposta = client.put(
        f"/api/v1/edificacoes/{edificacao_id}",
        json={"nome": f"Ed. {MARCA}", "endereco": ENDERECO, "numero_unidades": 50},
        headers=auth_headers,
    )
    assert resposta.status_code == 200, resposta.text
    assert {k: resposta.json()[k] for k in CAMPOS_LOCAL} == {**CAMPOS_LOCAL, "numero_unidades": 50}


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("ano_construcao", 1799),
        ("ano_construcao", date.today().year + 1),
        ("numero_pavimentos", -1),
        ("numero_unidades", -3),
        ("area_terreno_m2", -0.5),
        ("bairro", "B" * 121),
        ("contato_local_nome", "N" * 121),
        ("contato_local_telefone", "9" * 41),
    ],
)
def test_edificacao_valores_invalidos_dao_422(client, auth_headers, criados, campo, valor):
    _assert_422(_edificacao(client, auth_headers, criados, **{campo: valor}))


def test_edificacao_limites_aceitos(client, auth_headers, criados):
    resposta = _edificacao(
        client, auth_headers, criados, ano_construcao=1800, numero_pavimentos=0, numero_unidades=0, area_terreno_m2=0
    )
    assert resposta.status_code == 201, resposta.text
    resposta = _edificacao(client, auth_headers, criados, ano_construcao=date.today().year)
    assert resposta.status_code == 201, resposta.text


def test_edificacao_ano_invalido_traz_mensagem_em_portugues(client, auth_headers, criados):
    resposta = _edificacao(client, auth_headers, criados, ano_construcao=1500)
    _assert_422(resposta)
    assert "ano de construção deve estar entre 1800" in resposta.text


def test_edificacao_put_com_valor_invalido_da_422(client, auth_headers, criados):
    edificacao_id = _edificacao(client, auth_headers, criados).json()["id"]
    resposta = client.put(
        f"/api/v1/edificacoes/{edificacao_id}",
        json={"nome": f"Ed. {MARCA}", "endereco": ENDERECO, "numero_pavimentos": -2},
        headers=auth_headers,
    )
    _assert_422(resposta)


# --- Responsável / contratante --------------------------------------------------------


def test_responsavel_cria_e_le_endereco_e_representante(client, auth_headers, criados):
    resposta = _responsavel(client, auth_headers, criados, **CAMPOS_CONTRATANTE)
    assert resposta.status_code == 201, resposta.text
    assert {k: resposta.json()[k] for k in CAMPOS_CONTRATANTE} == CAMPOS_CONTRATANTE

    detalhe = client.get(f"/api/v1/responsaveis/{resposta.json()['id']}", headers=auth_headers)
    assert {k: detalhe.json()[k] for k in CAMPOS_CONTRATANTE} == CAMPOS_CONTRATANTE


def test_responsavel_put_sem_campos_preserva_e_null_zera(client, auth_headers, criados):
    responsavel_id = _responsavel(client, auth_headers, criados, **CAMPOS_CONTRATANTE).json()["id"]
    url = f"/api/v1/responsaveis/{responsavel_id}"

    resposta = client.put(url, json={"nome": f"Condomínio {MARCA}"}, headers=auth_headers)
    assert resposta.status_code == 200, resposta.text
    assert {k: resposta.json()[k] for k in CAMPOS_CONTRATANTE} == CAMPOS_CONTRATANTE

    resposta = client.put(url, json=dict.fromkeys(CAMPOS_CONTRATANTE), headers=auth_headers)
    assert resposta.status_code == 200, resposta.text
    assert all(resposta.json()[k] is None for k in CAMPOS_CONTRATANTE)


def test_responsavel_texto_vazio_vira_none(client, auth_headers, criados):
    resposta = _responsavel(client, auth_headers, criados, endereco="  ", representante_legal="")
    assert resposta.status_code == 201, resposta.text
    assert all(resposta.json()[k] is None for k in CAMPOS_CONTRATANTE)


def test_responsavel_representante_acima_do_limite_da_422(client, auth_headers, criados):
    _assert_422(_responsavel(client, auth_headers, criados, representante_legal="R" * 161))
    _assert_422(_responsavel(client, auth_headers, criados, representante_legal_cargo="C" * 81))
    _assert_422(_responsavel(client, auth_headers, criados, representante_legal_cpf="1" * 21))
    responsavel_id = _responsavel(client, auth_headers, criados).json()["id"]
    resposta = client.put(
        f"/api/v1/responsaveis/{responsavel_id}", json={"representante_legal": "R" * 161}, headers=auth_headers
    )
    _assert_422(resposta)


# --- Contrato -------------------------------------------------------------------------


def test_contrato_cria_e_le_data_assinatura_e_valor(client, auth_headers, criados, cenario_contrato):
    corpo = _payload_contrato(cenario_contrato, data_assinatura="2026-03-15", valor_contrato=158750.4)
    resposta = _contrato(client, auth_headers, criados, corpo)
    assert resposta.status_code == 201, resposta.text
    assert resposta.json()["data_assinatura"] == "2026-03-15"
    # Número decimal no JSON (não string).
    assert resposta.json()["valor_contrato"] == 158750.4
    assert isinstance(resposta.json()["valor_contrato"], float)

    detalhe = client.get(f"/api/v1/contratos/{resposta.json()['id']}", headers=auth_headers)
    assert detalhe.status_code == 200
    assert (detalhe.json()["data_assinatura"], detalhe.json()["valor_contrato"]) == ("2026-03-15", 158750.4)
    assert detalhe.json()["contratante_id"] == cenario_contrato["contratante_id"]

    lista = client.get(
        "/api/v1/contratos", params={"edificacao_id": cenario_contrato["edificacao_id"]}, headers=auth_headers
    )
    item = next(i for i in lista.json()["items"] if i["id"] == resposta.json()["id"])
    assert item["valor_contrato"] == 158750.4


def test_contrato_sem_campos_novos_continua_valido(client, auth_headers, criados, cenario_contrato):
    resposta = _contrato(client, auth_headers, criados, _payload_contrato(cenario_contrato))
    assert resposta.status_code == 201, resposta.text
    assert (resposta.json()["data_assinatura"], resposta.json()["valor_contrato"]) == (None, None)


def test_contrato_put_sem_campos_preserva_e_null_zera(client, auth_headers, criados, cenario_contrato):
    corpo = _payload_contrato(cenario_contrato, data_assinatura="2026-01-10", valor_contrato="2500.00")
    criado = _contrato(client, auth_headers, criados, corpo).json()
    url = f"/api/v1/contratos/{criado['id']}"

    sem_campos = _payload_contrato(cenario_contrato, numero=criado["numero"], objeto="Objeto alterado")
    resposta = client.put(url, json=sem_campos, headers=auth_headers)
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["objeto"] == "Objeto alterado"
    assert (resposta.json()["data_assinatura"], resposta.json()["valor_contrato"]) == ("2026-01-10", 2500.0)

    com_null = {**sem_campos, "data_assinatura": None, "valor_contrato": None}
    resposta = client.put(url, json=com_null, headers=auth_headers)
    assert resposta.status_code == 200, resposta.text
    assert (resposta.json()["data_assinatura"], resposta.json()["valor_contrato"]) == (None, None)


@pytest.mark.parametrize("valor", [-0.01, -100, "1000000000000.00", 10.123, "abc"])
def test_contrato_valor_invalido_da_422(client, auth_headers, criados, cenario_contrato, valor):
    resposta = _contrato(client, auth_headers, criados, _payload_contrato(cenario_contrato, valor_contrato=valor))
    _assert_422(resposta)


def test_contrato_valor_negativo_traz_mensagem_em_portugues(client, auth_headers, criados, cenario_contrato):
    resposta = _contrato(client, auth_headers, criados, _payload_contrato(cenario_contrato, valor_contrato=-1))
    _assert_422(resposta)
    assert "não pode ser negativo" in resposta.text


def test_contrato_valor_zero_e_maximo_aceitos(client, auth_headers, criados, cenario_contrato):
    for valor, esperado in ((0, 0.0), ("999999999999.99", 999999999999.99)):
        resposta = _contrato(client, auth_headers, criados, _payload_contrato(cenario_contrato, valor_contrato=valor))
        assert resposta.status_code == 201, resposta.text
        assert resposta.json()["valor_contrato"] == esperado


def test_contrato_data_assinatura_invalida_da_422(client, auth_headers, criados, cenario_contrato):
    corpo = _payload_contrato(cenario_contrato, data_assinatura="2026-02-30")
    _assert_422(_contrato(client, auth_headers, criados, corpo))


def test_contrato_com_contratante_inexistente_e_recusado(client, auth_headers, criados, cenario_contrato):
    inexistente = str(uuid.uuid4())
    corpo = _payload_contrato(cenario_contrato, contratante_id=inexistente)
    resposta = _contrato(client, auth_headers, criados, corpo)
    assert resposta.status_code == 404, resposta.text
    assert resposta.headers["content-type"].startswith("application/problem+json")
    assert resposta.json()["detail"] == f"Contratante '{inexistente}' não encontrado."


def test_contrato_put_com_contratante_inexistente_e_recusado(client, auth_headers, criados, cenario_contrato):
    criado = _contrato(client, auth_headers, criados, _payload_contrato(cenario_contrato)).json()
    corpo = _payload_contrato(cenario_contrato, numero=criado["numero"], contratante_id=str(uuid.uuid4()))
    resposta = client.put(f"/api/v1/contratos/{criado['id']}", json=corpo, headers=auth_headers)
    assert resposta.status_code == 404, resposta.text
    assert "Contratante" in resposta.json()["detail"]

    detalhe = client.get(f"/api/v1/contratos/{criado['id']}", headers=auth_headers)
    assert detalhe.json()["contratante_id"] == cenario_contrato["contratante_id"]
