"""Validação de `assinatura_storage_key` em `POST`/`PUT /responsaveis` (R-20, V1-01).

Storage falso (sem MinIO): só `exists` é usado. Os testes da API usam PostgreSQL real
(`05_infra/docker-compose.yml`), como `tests/test_responsaveis_update.py`.
"""
import uuid

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.deps import get_storage_factory
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import DomainError
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Responsavel, Usuario
from app.scripts.relatorio_orfaos import consultar_chaves_vinculadas
from app.services.foto_service import validar_assinatura_storage_key

CHAVE_VALIDA = "fotos/6f1c2a3e-1111-4222-8333-444455556666.png"
CHAVE_NOVA = "fotos/9a8b7c6d-5555-4666-8777-888899990000.jpg"
CHAVE_ANTIGA = "fotos/0b1c2d3e-aaaa-4bbb-8ccc-ddddeeeeffff.webp"


class _StorageFalso:
    def __init__(self, existentes: set[str]):
        self.existentes = existentes
        self.deletes: list[str] = []

    def exists(self, key: str) -> bool:
        return key in self.existentes

    def delete(self, key: str) -> None:  # nunca deve ser chamado por validação
        self.deletes.append(key)


# --- Unidade: serviço de validação (sem banco) ---------------------------------------


def test_chave_valida_existente_passa():
    validar_assinatura_storage_key(CHAVE_VALIDA, _StorageFalso({CHAVE_VALIDA}))


def test_chave_fora_do_padrao_gera_422():
    with pytest.raises(DomainError) as exc:
        validar_assinatura_storage_key("../fotos/x.png", _StorageFalso(set()))
    assert exc.value.type_suffix == "storage-key-invalida"


def test_chave_de_outro_prefixo_gera_422():
    outro = "contratos/6f1c2a3e-1111-4222-8333-444455556666.png"
    with pytest.raises(DomainError):
        validar_assinatura_storage_key(outro, _StorageFalso({outro}))


def test_chave_no_padrao_mas_inexistente_gera_422():
    with pytest.raises(DomainError) as exc:
        validar_assinatura_storage_key(CHAVE_VALIDA, _StorageFalso(set()))
    assert exc.value.type_suffix == "assinatura-storage-key-inexistente"


# --- API: POST e PUT /responsaveis ---------------------------------------------------

_settings = get_settings()
_test_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_TestSessionLocal = async_sessionmaker(bind=_test_engine, expire_on_commit=False)

_storage = _StorageFalso(set())


async def _override_get_db():
    async with _TestSessionLocal() as session:
        yield session


def _override_storage_factory():
    return lambda: _storage


app.dependency_overrides[get_db] = _override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def _storage_falso_so_neste_arquivo(monkeypatch):
    """A leitura de fotos usa a mesma dependência (T195): a troca não pode vazar para outros arquivos."""
    monkeypatch.setitem(app.dependency_overrides, get_storage_factory, _override_storage_factory)


async def _criar_auditor() -> uuid.UUID:
    async with _TestSessionLocal() as session:
        usuario = Usuario(
            nome="Auditor assinatura R-20",
            email=f"auditor-r20-{uuid.uuid4()}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte-123"),
            ativo=True,
            role="auditor",
        )
        session.add(usuario)
        await session.commit()
        await session.refresh(usuario)
        return usuario.id


async def _criar_responsavel(assinatura: str | None) -> uuid.UUID:
    async with _TestSessionLocal() as session:
        responsavel = Responsavel(
            nome="Responsável assinatura R-20", tipo="fiscal", assinatura_storage_key=assinatura
        )
        session.add(responsavel)
        await session.commit()
        await session.refresh(responsavel)
        return responsavel.id


async def _limpar(responsavel_ids: list[uuid.UUID], usuario_ids: list[uuid.UUID]) -> None:
    async with _TestSessionLocal() as session:
        await session.execute(delete(Responsavel).where(Responsavel.id.in_(responsavel_ids)))
        await session.execute(delete(Usuario).where(Usuario.id.in_(usuario_ids)))
        await session.commit()


@pytest_asyncio.fixture
async def auditor_headers():
    usuario_id = await _criar_auditor()
    yield {"Authorization": f"Bearer {create_access_token(subject=str(usuario_id))}"}
    await _limpar([], [usuario_id])


@pytest_asyncio.fixture
async def responsavel_com_assinatura_antiga():
    """Registro anterior à validação: já tem uma chave gravada que não está no storage falso."""
    rid = await _criar_responsavel(CHAVE_ANTIGA)
    yield rid
    await _limpar([rid], [])


@pytest_asyncio.fixture
async def ids_para_limpar():
    ids: list[uuid.UUID] = []
    yield ids
    await _limpar(ids, [])


@pytest.fixture(autouse=True)
def _storage_limpo():
    global _storage
    _storage = _StorageFalso({CHAVE_VALIDA, CHAVE_NOVA})
    yield


async def test_consulta_de_vinculos_le_a_assinatura_no_banco(responsavel_com_assinatura_antiga):
    """O relatório de órfãos (DEC-64) precisa achar a chave que só existe em `responsaveis`."""
    assert CHAVE_ANTIGA in await consultar_chaves_vinculadas()


def test_post_com_chave_fora_do_padrao_retorna_422(auditor_headers):
    resp = client.post(
        "/api/v1/responsaveis",
        json={"nome": "Fiscal", "tipo": "fiscal", "assinatura_storage_key": "../segredo.png"},
        headers=auditor_headers,
    )
    assert resp.status_code == 422
    assert resp.json()["type"].endswith("storage-key-invalida")


def test_post_com_chave_inexistente_no_storage_retorna_422(auditor_headers):
    chave_ausente = "fotos/11111111-2222-4333-8444-555555555555.png"
    resp = client.post(
        "/api/v1/responsaveis",
        json={"nome": "Fiscal", "tipo": "fiscal", "assinatura_storage_key": chave_ausente},
        headers=auditor_headers,
    )
    assert resp.status_code == 422


def test_post_com_chave_valida_cria(auditor_headers, ids_para_limpar):
    resp = client.post(
        "/api/v1/responsaveis",
        json={"nome": "Fiscal", "tipo": "fiscal", "assinatura_storage_key": CHAVE_VALIDA},
        headers=auditor_headers,
    )
    # Registra o id antes das asserções: a limpeza do fixture roda mesmo se alguma falhar.
    if resp.status_code == 201:
        ids_para_limpar.append(uuid.UUID(resp.json()["id"]))
    assert resp.status_code == 201
    assert resp.json()["assinatura_storage_key"] == CHAVE_VALIDA


def test_put_com_chave_nova_invalida_retorna_422(auditor_headers, responsavel_com_assinatura_antiga):
    resp = client.put(
        f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}",
        json={"assinatura_storage_key": "fotos/nao-e-uuid.png"},
        headers=auditor_headers,
    )
    assert resp.status_code == 422


def test_put_com_chave_inexistente_retorna_422_e_nao_altera(auditor_headers, responsavel_com_assinatura_antiga):
    resp = client.put(
        f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}",
        json={"assinatura_storage_key": "fotos/11111111-2222-4333-8444-555555555555.png"},
        headers=auditor_headers,
    )
    assert resp.status_code == 422
    assert resp.json()["type"].endswith("assinatura-storage-key-inexistente")
    lido = client.get(f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}", headers=auditor_headers)
    assert lido.json()["assinatura_storage_key"] == CHAVE_ANTIGA


def test_sem_assinatura_nova_nao_abre_o_storage(
    auditor_headers, responsavel_com_assinatura_antiga, ids_para_limpar, monkeypatch
):
    """Cadastro e edição sem chave nova não dependem do storage estar no ar."""

    def indisponivel():
        raise AssertionError("o storage não deve ser aberto")

    monkeypatch.setitem(app.dependency_overrides, get_storage_factory, lambda: indisponivel)
    criado = client.post(
        "/api/v1/responsaveis", json={"nome": "Fiscal sem assinatura", "tipo": "fiscal"}, headers=auditor_headers
    )
    assert criado.status_code == 201
    ids_para_limpar.append(uuid.UUID(criado.json()["id"]))
    url = f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}"
    for corpo in ({"nome": "Renomeado"}, {"assinatura_storage_key": CHAVE_ANTIGA}, {"assinatura_storage_key": None}):
        assert client.put(url, json=corpo, headers=auditor_headers).status_code == 200, corpo


def test_put_com_chave_antiga_inalterada_nao_revalida(auditor_headers, responsavel_com_assinatura_antiga):
    # CHAVE_ANTIGA não existe no storage falso: se fosse revalidada, daria 422.
    resp = client.put(
        f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}",
        json={"assinatura_storage_key": CHAVE_ANTIGA, "nome": "Renomeado R-20"},
        headers=auditor_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["nome"] == "Renomeado R-20"
    assert resp.json()["assinatura_storage_key"] == CHAVE_ANTIGA


def test_put_com_chave_nova_valida_atualiza(auditor_headers, responsavel_com_assinatura_antiga):
    resp = client.put(
        f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}",
        json={"assinatura_storage_key": CHAVE_NOVA},
        headers=auditor_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["assinatura_storage_key"] == CHAVE_NOVA


def test_put_com_null_limpa_a_assinatura(auditor_headers, responsavel_com_assinatura_antiga):
    resp = client.put(
        f"/api/v1/responsaveis/{responsavel_com_assinatura_antiga}",
        json={"assinatura_storage_key": None},
        headers=auditor_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["assinatura_storage_key"] is None
