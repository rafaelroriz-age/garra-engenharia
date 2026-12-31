"""Proteções do MVP: isolamento do dashboard do portal, assinaturas, documentos técnicos e login."""
import uuid

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.v1 import auth as auth_api
from app.api.v1.edificacoes import _nome_seguro
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import (
    Contrato,
    Edificacao,
    EventoAuditoria,
    Inspecao,
    Ocorrencia,
    Responsavel,
    SistemaPredial,
    Usuario,
)
from app.services.storage import get_storage_client

_engine = create_async_engine(get_settings().database_url, poolclass=NullPool, future=True)
_Sessao = async_sessionmaker(bind=_engine, expire_on_commit=False)


class _StorageFalso:
    def __init__(self):
        self.objetos: dict[str, bytes] = {}

    def upload(self, key, file_bytes, content_type, **_):
        self.objetos[key] = file_bytes
        return key

    def exists(self, key):
        return key in self.objetos

    def delete(self, key):
        self.objetos.pop(key, None)


@pytest.fixture
def storage():
    return _StorageFalso()


@pytest.fixture
def client(storage):
    async def _db():
        async with _Sessao() as session:
            yield session

    antes = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_storage_client] = lambda: storage
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.dependency_overrides.update(antes)


def _auth(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}


@pytest_asyncio.fixture
async def cenario():
    """Dois contratantes com contratos na MESMA edificação, um auditor e um auxiliar."""
    s = uuid.uuid4().hex[:8]
    chave = f"fotos/{uuid.uuid4()}.png"
    async with _Sessao() as db:
        usuarios = {
            papel: Usuario(
                nome=papel, email=f"{papel}-{s}@garra.com", senha_hash=hash_password("senha-forte-123"),
                ativo=True, role=role,
            )
            for papel, role in [("a", "cliente"), ("b", "cliente"), ("aud", "auditor"), ("aux", "auxiliar")]
        }
        db.add_all(usuarios.values())
        await db.flush()
        resp_a = Responsavel(nome="A", tipo="sindico", usuario_id=usuarios["a"].id)
        resp_b = Responsavel(
            nome="B", tipo="sindico", usuario_id=usuarios["b"].id, assinatura_storage_key=chave
        )
        edificacao = Edificacao(nome=f"Ed {s}", endereco="Rua X")
        sistema = SistemaPredial(nome=f"Sistema {s}", ordem=1)
        db.add_all([resp_a, resp_b, edificacao, sistema])
        await db.flush()
        contratos, inspecoes = [], []
        for resp, total in ((resp_a, 1), (resp_b, 3)):
            contrato = Contrato(
                edificacao_id=edificacao.id, fiscal_id=resp.id, contratante_id=resp.id,
                numero=f"{resp.nome}-{s}", tipo_servico="LTIP", status="em_andamento",
            )
            db.add(contrato)
            await db.flush()
            inspecao = Inspecao(contrato_id=contrato.id, tipo="LTIP", status="em_andamento")
            db.add(inspecao)
            await db.flush()
            db.add_all(
                Ocorrencia(
                    inspecao_id=inspecao.id, sistema_id=sistema.id, situacao="NAO_CONFORME",
                    classificacao="ANOMALIA", grau_risco="CRITICO", seq_numero=n + 1,
                )
                for n in range(total)
            )
            contratos.append(contrato.id)
            inspecoes.append(inspecao.id)
        await db.commit()
        yield {**usuarios, "edificacao": edificacao.id, "chave": chave}
        for modelo, ids in (
            (Inspecao, inspecoes), (Contrato, contratos), (Edificacao, [edificacao.id]),
            (SistemaPredial, [sistema.id]), (Responsavel, [resp_a.id, resp_b.id]),
        ):
            if modelo is Inspecao:
                await db.execute(delete(Ocorrencia).where(Ocorrencia.inspecao_id.in_(ids)))
            await db.execute(delete(modelo).where(modelo.id.in_(ids)))
        ids_usuarios = [u.id for u in usuarios.values()]
        await db.execute(delete(EventoAuditoria).where(EventoAuditoria.usuario_id.in_(ids_usuarios)))
        await db.execute(delete(Usuario).where(Usuario.id.in_(ids_usuarios)))
        await db.commit()


def test_dashboard_do_portal_so_soma_contratos_do_proprio_contratante(client, cenario):
    url = f"/api/v1/portal/edificacoes/{cenario['edificacao']}/dashboard"
    for papel, esperado in (("a", 1), ("b", 3)):
        corpo = client.get(url, headers=_auth(cenario[papel])).json()
        assert corpo["conformidade_por_sistema"][0]["total"] == esperado


def test_dashboard_da_equipe_continua_somando_a_edificacao_inteira(client, cenario):
    corpo = client.get(
        f"/api/v1/edificacoes/{cenario['edificacao']}/dashboard", headers=_auth(cenario["aud"])
    ).json()
    assert corpo["conformidade_por_sistema"][0]["total"] == 4


def test_descarte_de_upload_recusa_imagem_de_assinatura(client, cenario, storage):
    storage.objetos[cenario["chave"]] = b"x"
    r = client.request(
        "DELETE", "/api/v1/fotos/upload", json={"storage_key": cenario["chave"]},
        headers=_auth(cenario["aux"]),
    )
    assert r.status_code == 409
    assert cenario["chave"] in storage.objetos


def test_documento_tecnico_e_anexado_com_nome_seguro_e_put_sem_lista_preserva(client, cenario, storage):
    base = f"/api/v1/edificacoes/{cenario['edificacao']}"
    h = _auth(cenario["aud"])
    for nome in ("../../../projeto.pdf", "planta baixa.dwg"):
        r = client.post(
            f"{base}/documentos", files={"arquivo": (nome, b"conteudo")}, data={"tipo": "projeto"}, headers=h
        )
        assert r.status_code == 201, r.text
    itens = r.json()["documentos_tecnicos"]["itens"]
    assert [i["nome"] for i in itens] == ["projeto.pdf", "planta baixa.dwg"]
    prefixo = f"edificacoes/{cenario['edificacao']}/documentos/"
    assert all(k.startswith(prefixo) and ".." not in k and k.count("/") == 3 for k in storage.objetos)

    r = client.put(base, json={"nome": "Novo nome", "endereco": "Rua Y"}, headers=h)
    assert r.status_code == 200, r.text
    assert len(r.json()["documentos_tecnicos"]["itens"]) == 2


@pytest.mark.parametrize("nome", ["pagina.html", "script.svg", "sem-extensao"])
def test_documento_tecnico_de_tipo_nao_aceito_e_recusado(client, cenario, storage, nome):
    r = client.post(
        f"/api/v1/edificacoes/{cenario['edificacao']}/documentos",
        files={"arquivo": (nome, b"x")}, data={"tipo": "projeto"}, headers=_auth(cenario["aud"]),
    )
    assert r.status_code == 422
    assert not storage.objetos


def test_auxiliar_nao_envia_documento_tecnico(client, cenario):
    r = client.post(
        f"/api/v1/edificacoes/{cenario['edificacao']}/documentos",
        files={"arquivo": ("a.pdf", b"x")}, data={"tipo": "projeto"}, headers=_auth(cenario["aux"]),
    )
    assert r.status_code == 403


@pytest.mark.parametrize(
    ("entrada", "saida"),
    [("..\\..\\a.pdf", "a.pdf"), ("a..pdf", "a.pdf"), (None, "documento"), ("ART nº 1.pdf", "ART nº 1.pdf")],
)
def test_nome_seguro(entrada, saida):
    assert _nome_seguro(entrada) == saida


def test_login_de_conta_inexistente_tambem_verifica_hash(client, monkeypatch):
    chamadas = []
    monkeypatch.setattr(auth_api, "verify_password", lambda s, h: chamadas.append(h) or False)
    r = client.post(
        "/api/v1/auth/login", json={"email": f"{uuid.uuid4().hex}@garra.com", "senha": "qualquer-senha"}
    )
    assert r.status_code == 401
    assert len(chamadas) == 1
