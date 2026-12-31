"""T195: as leituras devolvem as fotos com URL assinada, e o storage não trava nem derruba a API.

Storage em memória; só o PostgreSQL é real. Dados fictícios, apagados ao final.
"""
import asyncio
import io
import logging
import time
import uuid
from datetime import date

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import delete, event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.deps import get_storage_factory
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.main import app
from app.models import (
    Contrato,
    Edificacao,
    EventoAuditoria,
    Foto,
    Inspecao,
    Ocorrencia,
    Responsavel,
    SistemaPredial,
    Usuario,
    Visita,
)
from app.repositories import foto_repository
from app.services import foto_service, image_processing
from app.services.storage import get_storage_client

_engine = create_async_engine(get_settings().database_url, poolclass=NullPool, future=True)
_Sessao = async_sessionmaker(bind=_engine, expire_on_commit=False)


def _no_event_loop() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


class _StorageFalso:
    """Registra cada chamada e se ela rodou na thread do event loop."""

    def __init__(self):
        self.objetos: dict[str, bytes] = {}
        self.chamadas: list[tuple[str, bool]] = []
        self.falhar: set[str] = set()
        self.chaves_sem_assinatura: set[str] = set()
        self.expiracoes: set[int] = set()

    def _registrar(self, nome):
        self.chamadas.append((nome, _no_event_loop()))
        if nome in self.falhar:
            raise RuntimeError("storage fora do ar")

    def upload(self, key, file_bytes, content_type, **_):
        self._registrar("upload")
        self.objetos[key] = file_bytes
        return key

    def exists(self, key):
        self._registrar("exists")
        return key in self.objetos

    def delete(self, key):
        self._registrar("delete")
        self.objetos.pop(key, None)

    def generate_presigned_url(self, key, expires_in):
        self._registrar("assinar")
        if key in self.chaves_sem_assinatura:
            raise RuntimeError("chave recusada")
        self.expiracoes.add(expires_in)
        return f"https://storage.exemplo/{key}?assinatura=x"


def _url(chave: str) -> str:
    return f"https://storage.exemplo/{chave}?assinatura=x"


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
    app.dependency_overrides[get_storage_factory] = lambda: lambda: storage
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.dependency_overrides.update(antes)


def _auth(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}


@pytest_asyncio.fixture
async def cenario():
    """Inspeção RFO com três ocorrências (a primeira com duas fotos, as outras com uma) e uma visita com foto."""
    s = uuid.uuid4().hex[:8]
    async with _Sessao() as db:
        auditor, cliente = (
            Usuario(nome=role, email=f"t195-{role}-{s}@example.com", senha_hash="x", ativo=True, role=role)
            for role in ("auditor", "cliente")
        )
        db.add_all([auditor, cliente])
        await db.flush()
        resp = Responsavel(nome="Contratante fictício", tipo="sindico", usuario_id=cliente.id)
        edificacao = Edificacao(nome=f"Ed {s}", endereco="Rua Fictícia, 1")
        sistema = SistemaPredial(nome=f"Sistema {s}", ordem=1)
        db.add_all([resp, edificacao, sistema])
        await db.flush()
        contrato = Contrato(
            edificacao_id=edificacao.id, fiscal_id=resp.id, contratante_id=resp.id,
            numero=f"T195-{s}", tipo_servico="RFO", status="em_andamento",
        )
        db.add(contrato)
        await db.flush()
        inspecao = Inspecao(contrato_id=contrato.id, tipo="RFO", status="em_andamento")
        db.add(inspecao)
        await db.flush()
        ocorrencias = [
            Ocorrencia(
                inspecao_id=inspecao.id, sistema_id=sistema.id, situacao="NAO_CONFORME",
                classificacao="ANOMALIA", tipo_anomalia="Endógena", grau_risco="CRITICO", seq_numero=n,
            )
            for n in (1, 2, 3)
        ]
        visita = Visita(inspecao_id=inspecao.id, data=date(2026, 7, 1), servicos_executados="Fundação", seq_numero=1)
        db.add_all([*ocorrencias, visita])
        await db.flush()

        def foto(ordem, **vinculo):
            return Foto(storage_key=f"fotos/{uuid.uuid4()}.png", origem="upload_manual", ordem=ordem, **vinculo)

        # Inseridas fora de ordem de propósito.
        segunda = foto(2, ocorrencia_id=ocorrencias[0].id)
        primeira = foto(1, ocorrencia_id=ocorrencias[0].id)
        demais = [foto(1, ocorrencia_id=o.id) for o in ocorrencias[1:]]
        da_visita = foto(1, visita_id=visita.id)
        db.add_all([segunda, primeira, *demais, da_visita])
        await db.commit()
    try:
        yield {
            "auditor": auditor, "cliente": cliente, "edificacao": edificacao.id, "inspecao": inspecao.id,
            "sistema": sistema.id, "ocorrencia": ocorrencias[0].id, "visita": visita.id,
            "fotos": [primeira, segunda], "foto_visita": da_visita,
        }
    finally:
        async with _Sessao() as db:
            ocs = Ocorrencia.__table__.select().where(Ocorrencia.inspecao_id == inspecao.id)
            ids = [linha.id for linha in (await db.execute(ocs)).all()]
            await db.execute(delete(Foto).where(Foto.ocorrencia_id.in_(ids) | (Foto.visita_id == visita.id)))
            await db.execute(delete(Ocorrencia).where(Ocorrencia.inspecao_id == inspecao.id))
            for obj in (visita, inspecao, contrato, edificacao, sistema, resp):
                await db.execute(delete(type(obj)).where(type(obj).id == obj.id))
            usuarios = [auditor.id, cliente.id]
            await db.execute(delete(EventoAuditoria).where(EventoAuditoria.usuario_id.in_(usuarios)))
            await db.execute(delete(Usuario).where(Usuario.id.in_(usuarios)))
            await db.commit()


def _executar(coro):
    """Loop próprio, sem mexer no loop corrente do pytest-asyncio (mesmo padrão de test_fotos.py)."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _foto_no_banco(foto_id: uuid.UUID) -> Foto | None:
    async def ler():
        async with _Sessao() as db:
            return await db.get(Foto, foto_id)

    return _executar(ler())


def _payload(cenario, **extra) -> dict:
    return {
        "inspecao_id": str(cenario["inspecao"]), "sistema_id": str(cenario["sistema"]), "situacao": "NAO_CONFORME",
        "classificacao": "ANOMALIA", "tipo_anomalia": "Endógena", "grau_risco": "CRITICO", **extra,
    }


def test_ocorrencia_devolve_fotos_com_url_assinada_em_get_put_e_lista(client, cenario, storage):
    auth, url = _auth(cenario["auditor"]), f"/api/v1/ocorrencias/{cenario['ocorrencia']}"
    esperado = [(str(f.id), _url(f.storage_key)) for f in cenario["fotos"]]

    detalhe = client.get(url, headers=auth)
    alterada = client.put(url, json=_payload(cenario, descricao="Texto novo"), headers=auth)
    lista = client.get(f"/api/v1/inspecoes/{cenario['inspecao']}/ocorrencias", headers=auth)

    assert (detalhe.status_code, alterada.status_code, lista.status_code) == (200, 200, 200)
    assert alterada.json()["descricao"] == "Texto novo"
    for corpo in (detalhe.json(), alterada.json(), lista.json()["items"][0]):
        assert [(f["id"], f["url_publica"]) for f in corpo["fotos"]] == esperado
    assert [len(o["fotos"]) for o in lista.json()["items"]] == [2, 1, 1]
    assert storage.expiracoes == {15 * 60}
    # A URL vence: nunca pode ir para o banco.
    assert all(_foto_no_banco(f.id).url_publica is None for f in cenario["fotos"])


def test_criar_ocorrencia_devolve_fotos_vazias_sem_abrir_o_storage(client, cenario, storage):
    r = client.post(
        f"/api/v1/inspecoes/{cenario['inspecao']}/ocorrencias", json=_payload(cenario), headers=_auth(cenario["auditor"])
    )
    assert r.status_code == 201
    assert r.json()["fotos"] == []
    assert storage.chamadas == []


def test_visita_inspecao_e_foto_devolvem_url_assinada(client, cenario):
    auth, foto = _auth(cenario["auditor"]), cenario["foto_visita"]
    visita = f"/api/v1/visitas/{cenario['visita']}"

    urls = [
        client.get(visita, headers=auth).json()["fotos"][0]["url_publica"],
        client.put(visita, json={"observacoes": "ok"}, headers=auth).json()["fotos"][0]["url_publica"],
        client.get(f"/api/v1/inspecoes/{cenario['inspecao']}", headers=auth).json()["visitas"][0]["fotos"][0]["url_publica"],
        client.get(f"/api/v1/fotos/{foto.id}", headers=auth).json()["url_publica"],
        client.put(f"/api/v1/fotos/{foto.id}", json={"legenda": "Nova"}, headers=auth).json()["url_publica"],
    ]

    assert urls == [_url(foto.storage_key)] * 5
    assert _foto_no_banco(foto.id).url_publica is None


def test_listar_ocorrencias_nao_faz_uma_consulta_de_fotos_por_ocorrencia(client, cenario):
    consultas: list[str] = []

    def contar(_conn, _cursor, statement, *_):
        if "FROM fotos" in statement:
            consultas.append(statement)

    event.listen(_engine.sync_engine, "before_cursor_execute", contar)
    try:
        r = client.get(f"/api/v1/inspecoes/{cenario['inspecao']}/ocorrencias", headers=_auth(cenario["auditor"]))
    finally:
        event.remove(_engine.sync_engine, "before_cursor_execute", contar)
    assert len(r.json()["items"]) == 3
    assert len(consultas) == 1


def test_falha_ao_assinar_uma_foto_nao_afeta_as_outras(client, cenario, storage, caplog):
    boa, ruim = cenario["fotos"]
    storage.chaves_sem_assinatura.add(ruim.storage_key)
    with caplog.at_level(logging.WARNING, logger=foto_service.__name__):
        r = client.get(f"/api/v1/ocorrencias/{cenario['ocorrencia']}", headers=_auth(cenario["auditor"]))
    assert r.status_code == 200
    assert [f["url_publica"] for f in r.json()["fotos"]] == [_url(boa.storage_key), None]
    assert str(ruim.id) in caplog.text
    assert ruim.storage_key not in caplog.text


@pytest.mark.parametrize("modo", ["erro", "lento"])
def test_storage_indisponivel_nao_derruba_as_leituras(client, cenario, monkeypatch, caplog, modo):
    def abrir():
        if modo == "erro":
            raise RuntimeError("bucket inacessível")
        time.sleep(0.5)

    monkeypatch.setattr(foto_service, "_ASSINATURA_TIMEOUT_SECONDS", 0.05)
    app.dependency_overrides[get_storage_factory] = lambda: abrir
    caminhos = [
        f"ocorrencias/{cenario['ocorrencia']}", f"inspecoes/{cenario['inspecao']}/ocorrencias",
        f"visitas/{cenario['visita']}", f"inspecoes/{cenario['inspecao']}", f"fotos/{cenario['foto_visita'].id}",
    ]
    with caplog.at_level(logging.WARNING, logger=foto_service.__name__):
        respostas = [client.get(f"/api/v1/{c}", headers=_auth(cenario["auditor"])) for c in caminhos]
    assert [r.status_code for r in respostas] == [200] * 5
    assert all('"url_publica":null' in r.text and "https://" not in r.text for r in respostas)
    assert caplog.text.count("Storage indisponível") == 5


def test_portal_do_cliente_nao_passa_a_expor_fotos(client, cenario):
    auth = _auth(cenario["cliente"])
    r = client.get(f"/api/v1/portal/edificacoes/{cenario['edificacao']}/acompanhamento", headers=auth)
    assert r.status_code == 200
    ocorrencia = r.json()["contratos"][0]["ocorrencias"][0]
    assert "fotos" not in ocorrencia
    assert "url_publica" not in r.text and "storage" not in r.text
    for caminho in (f"ocorrencias/{cenario['ocorrencia']}", f"fotos/{cenario['foto_visita'].id}"):
        assert client.get(f"/api/v1/{caminho}", headers=auth).status_code == 403


def test_remover_so_apaga_do_storage_depois_do_commit(client, cenario, storage, monkeypatch):
    foto = cenario["foto_visita"]
    storage.objetos[foto.storage_key] = b"x"
    apagar = storage.delete
    existia_no_banco = []

    def delete_conferindo(key):
        existia_no_banco.append(_foto_no_banco(foto.id) is not None)
        apagar(key)

    monkeypatch.setattr(storage, "delete", delete_conferindo)
    r = client.delete(f"/api/v1/fotos/{foto.id}", headers=_auth(cenario["auditor"]))
    assert r.status_code == 204
    assert existia_no_banco == [False]
    assert storage.objetos == {}


@pytest.mark.asyncio
async def test_commit_que_falha_na_remocao_preserva_o_objeto(cenario, storage, monkeypatch):
    foto = cenario["foto_visita"]
    storage.objetos[foto.storage_key] = b"x"

    async def falhar(_db, _foto):
        raise RuntimeError("banco caiu")

    monkeypatch.setattr(foto_repository, "delete", falhar)
    async with _Sessao() as db:
        with pytest.raises(RuntimeError, match="banco caiu"):
            await foto_service.remover(db, foto.id, storage, usuario=cenario["auditor"])
    assert foto.storage_key in storage.objetos


def test_falha_do_storage_na_remocao_vira_log(client, cenario, storage, caplog):
    foto = cenario["foto_visita"]
    storage.falhar.add("delete")
    with caplog.at_level(logging.ERROR, logger=foto_service.__name__):
        r = client.delete(f"/api/v1/fotos/{foto.id}", headers=_auth(cenario["auditor"]))
    assert r.status_code == 204
    assert _foto_no_banco(foto.id) is None
    assert str(foto.id) in caplog.text
    assert foto.storage_key not in caplog.text


def test_pillow_e_storage_rodam_fora_do_event_loop(client, cenario, storage, monkeypatch):
    original = image_processing.reprocessar_imagem
    pillow_no_loop = []

    def espiar(conteudo):
        pillow_no_loop.append(_no_event_loop())
        return original(conteudo)

    monkeypatch.setattr(image_processing, "reprocessar_imagem", espiar)
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), color="red").save(buffer, format="PNG")
    auth = _auth(cenario["auditor"])

    def enviar() -> str:
        r = client.post("/api/v1/fotos/upload", files={"arquivo": ("f.png", buffer.getvalue(), "image/png")}, headers=auth)
        assert r.status_code == 201
        return r.json()["storage_key"]

    foto = client.post(
        f"/api/v1/ocorrencias/{cenario['ocorrencia']}/fotos",
        json={"storage_key": enviar(), "origem": "upload_manual"}, headers=auth,
    )
    assert foto.status_code == 201
    assert foto.json()["url_publica"] == _url(foto.json()["storage_key"])
    assert client.delete(f"/api/v1/fotos/{foto.json()['id']}", headers=auth).status_code == 204
    descarte = client.request("DELETE", "/api/v1/fotos/upload", json={"storage_key": enviar()}, headers=auth)
    assert descarte.status_code == 204

    assert pillow_no_loop == [False, False]
    assert {nome for nome, _ in storage.chamadas} == {"upload", "assinar", "exists", "delete"}
    assert not any(no_loop for _, no_loop in storage.chamadas)
