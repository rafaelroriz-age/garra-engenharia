"""T199: integridade de ocorrências, contratos e contas sob concorrência, média GUT, período e índices.

As corridas usam `httpx.AsyncClient` no mesmo event loop do teste. Onde a ordem importa, o teste
abre a transação concorrente à mão, confere que a requisição ficou esperando e só então confirma.
"""
import asyncio
import uuid
from datetime import date

import httpx
import pytest
import pytest_asyncio
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import delete, func, or_, select, text, update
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
    Ocorrencia,
    Relatorio,
    Responsavel,
    SistemaPredial,
    Subsistema,
    Usuario,
    Visita,
)
from app.services import conta_service

_engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
_Sessao = async_sessionmaker(bind=_engine, expire_on_commit=False)


async def _override_get_db():
    async with _Sessao() as sessao:
        yield sessao


class Cenario:
    """Dados fictícios de um teste, todos com a mesma marca para a limpeza."""

    def __init__(self, marca: str) -> None:
        self.marca = marca

    def email(self) -> str:
        return f"t199-{self.marca}-{uuid.uuid4().hex[:6]}@garra.com"

    async def salvar(self, *objetos):
        async with _Sessao() as s:
            s.add_all(objetos)
            await s.commit()
        return objetos[0]

    async def contrato(self, tipo: str = "RFO", inicio: date | None = None) -> Contrato:
        contrato = Contrato(
            edificacao_id=self.edificacao.id,
            fiscal_id=self.fiscal.id,
            numero=f"T199-{self.marca}-{uuid.uuid4().hex[:6]}",
            tipo_servico=tipo,
            status="em_andamento",
            art_fiscalizacao="ART-T199",
            data_inicio=inicio,
        )
        await self.salvar(contrato)
        self.inspecao = await self.salvar(Inspecao(contrato_id=contrato.id, tipo=tipo, status="em_andamento"))
        return contrato

    def payload_contrato(self, contrato: Contrato, tipo: str) -> dict:
        return {
            "edificacao_id": str(self.edificacao.id),
            "fiscal_id": str(self.fiscal.id),
            "numero": contrato.numero,
            "tipo_servico": tipo,
            "art_fiscalizacao": "ART-T199",
            "executores": [
                {
                    "responsavel_legal_id": str(self.fiscal.id),
                    "razao_social": "Executora Fictícia",
                    "cnpj": "00.000.000/0000-00",
                    "art_execucao": "ART-E",
                }
            ],
        }

    def ocorrencia(self, seq: int = 1, **campos) -> Ocorrencia:
        return Ocorrencia(
            inspecao_id=self.inspecao.id,
            sistema_id=self.sistema.id,
            subsistema_id=self.subsistema.id,
            situacao="NAO_CONFORME",
            classificacao="FALHA",
            seq_numero=seq,
            **campos,
        )

    def visita(self) -> Visita:
        return Visita(inspecao_id=self.inspecao.id, seq_numero=1, data=date(2026, 7, 1), servicos_executados="Fundação")


@pytest_asyncio.fixture
async def cenario():
    c = Cenario(uuid.uuid4().hex[:8])
    c.edificacao = await c.salvar(Edificacao(nome=f"T199 {c.marca}", endereco="Rua Fictícia, 1"))
    c.fiscal = await c.salvar(Responsavel(nome=f"T199 {c.marca}", tipo="fiscal"))
    c.sistema = await c.salvar(SistemaPredial(nome=f"T199 {c.marca}", ordem=1))
    c.subsistema = await c.salvar(Subsistema(sistema_id=c.sistema.id, nome=f"T199 {c.marca}", ordem=1))
    c.auditor = await c.salvar(
        Usuario(nome="Auditora T199", email=c.email(), senha_hash=hash_password("senha-ficticia"), role="auditor")
    )
    yield c
    contratos = select(Contrato.id).where(Contrato.edificacao_id == c.edificacao.id)
    inspecoes = select(Inspecao.id).where(Inspecao.contrato_id.in_(contratos))
    async with _Sessao() as s:
        for modelo in (Ocorrencia, Visita, Relatorio):
            await s.execute(delete(modelo).where(modelo.inspecao_id.in_(inspecoes)))
        for modelo in (Inspecao, ContratoExecutor, ContratoNbr):
            await s.execute(delete(modelo).where(modelo.contrato_id.in_(contratos)))
        await s.execute(delete(Contrato).where(Contrato.edificacao_id == c.edificacao.id))
        await s.execute(delete(Subsistema).where(Subsistema.id == c.subsistema.id))
        await s.execute(delete(SistemaPredial).where(SistemaPredial.id == c.sistema.id))
        await s.execute(delete(Responsavel).where(Responsavel.nome.like(f"T199 {c.marca}%")))
        await s.execute(delete(Usuario).where(Usuario.email.like(f"t199-{c.marca}-%")))
        await s.execute(delete(Edificacao).where(Edificacao.id == c.edificacao.id))
        await s.commit()


@pytest_asyncio.fixture
async def api(cenario):
    app.dependency_overrides[get_db] = _override_get_db
    token = create_access_token(subject=str(cenario.auditor.id), versao=0)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://teste",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    ) as cliente:
        yield cliente


async def _esperando(tarefa: asyncio.Task) -> None:
    """Dá tempo de a requisição chegar à trava e confere que ela está parada lá."""
    await asyncio.sleep(1)
    assert not tarefa.done(), tarefa.result().text


# ---------------------------------------------------------------- (1) seq_numero


async def test_ocorrencias_simultaneas_nao_repetem_numero(api, cenario):
    await cenario.contrato("LTIP")
    corpo = {
        "inspecao_id": str(cenario.inspecao.id),
        "sistema_id": str(cenario.sistema.id),
        "situacao": "CONFORME",
        "classificacao": "NAO_SE_APLICA",
        "grau_risco": "MINIMO",
    }
    rota = f"/api/v1/inspecoes/{cenario.inspecao.id}/ocorrencias"
    respostas = await asyncio.gather(*(api.post(rota, json=corpo) for _ in range(8)))
    assert [r.status_code for r in respostas] == [201] * 8
    assert sorted(r.json()["seq_numero"] for r in respostas) == list(range(1, 9))


async def test_ocorrencia_continua_numerando_com_duplicata_antiga(api, cenario):
    """Sem UNIQUE: duas ocorrências antigas com o mesmo número não impedem criar a próxima."""
    await cenario.contrato("LTIP")
    await cenario.salvar(cenario.ocorrencia(3), cenario.ocorrencia(3))
    r = await api.post(
        f"/api/v1/inspecoes/{cenario.inspecao.id}/ocorrencias",
        json={
            "inspecao_id": str(cenario.inspecao.id),
            "sistema_id": str(cenario.sistema.id),
            "situacao": "CONFORME",
            "classificacao": "NAO_SE_APLICA",
            "grau_risco": "MINIMO",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["seq_numero"] == 4


# ---------------------------------------------------------------- (2) tipo do contrato


@pytest.mark.parametrize("registro", ["visitas", "ocorrências", "relatórios"])
async def test_trocar_tipo_com_registros_da_409(api, cenario, registro):
    contrato = await cenario.contrato("RFO")
    await cenario.salvar(
        {
            "visitas": cenario.visita,
            "ocorrências": cenario.ocorrencia,
            "relatórios": lambda: Relatorio(
                inspecao_id=cenario.inspecao.id, versao="V01", tipo="RFO", status="emitido"
            ),
        }[registro]()
    )
    rota = f"/api/v1/contratos/{contrato.id}"

    r = await api.put(rota, json=cenario.payload_contrato(contrato, "LTIP"))
    assert r.status_code == 409, r.text
    assert r.json()["type"].endswith("/contrato-tipo-com-registros")
    assert registro in r.json()["detail"]
    atual = (await api.get(rota)).json()
    assert (atual["tipo_servico"], atual["inspecao"]["tipo"], atual["executores"]) == ("RFO", "RFO", [])

    # Manter o tipo (mesmo em outra caixa) continua permitido.
    r = await api.put(rota, json=cenario.payload_contrato(contrato, "rfo"))
    assert r.status_code == 200, r.text


async def test_trocar_tipo_sem_registros_atualiza_a_inspecao(api, cenario):
    contrato = await cenario.contrato("RFO")
    r = await api.put(f"/api/v1/contratos/{contrato.id}", json=cenario.payload_contrato(contrato, "LTIP"))
    assert r.status_code == 200, r.text
    assert (r.json()["tipo_servico"], r.json()["inspecao"]["tipo"]) == ("LTIP", "LTIP")


async def test_tipo_antigo_fora_do_enum_pode_ser_corrigido_com_registros(api, cenario):
    contrato = await cenario.contrato("FISCALIZAÇÃO DE OBRA")
    await cenario.salvar(cenario.visita())
    r = await api.put(f"/api/v1/contratos/{contrato.id}", json=cenario.payload_contrato(contrato, "RFO"))
    assert r.status_code == 200, r.text


async def test_troca_de_tipo_espera_a_visita_em_andamento(api, cenario):
    contrato = await cenario.contrato("RFO")
    async with _Sessao() as s:
        await s.execute(select(Inspecao.id).where(Inspecao.id == cenario.inspecao.id).with_for_update())
        s.add(cenario.visita())
        await s.flush()
        tarefa = asyncio.create_task(
            api.put(f"/api/v1/contratos/{contrato.id}", json=cenario.payload_contrato(contrato, "LTIP"))
        )
        await _esperando(tarefa)
        await s.commit()
    assert (await tarefa).status_code == 409


async def test_visita_espera_a_troca_de_tipo_em_andamento(api, cenario):
    await cenario.contrato("RFO")
    async with _Sessao() as s:
        await s.execute(update(Inspecao).where(Inspecao.id == cenario.inspecao.id).values(tipo="LTIP"))
        tarefa = asyncio.create_task(
            api.post(
                f"/api/v1/inspecoes/{cenario.inspecao.id}/visitas",
                json={"data": "2026-07-01", "servicos_executados": "Fundação"},
            )
        )
        await _esperando(tarefa)
        await s.commit()
    r = await tarefa
    assert r.status_code == 409, r.text
    assert r.json()["type"].endswith("/visita-exige-inspecao-rfo")


# ---------------------------------------------------------------- (3) média GUT


@pytest.mark.parametrize(
    ("notas", "media"), [([5, None, 3, None], 4.0), ([None, None], 0.0)], ids=["ignora-vazias", "nenhuma"]
)
async def test_media_gut_so_conta_ocorrencia_com_nota(api, cenario, notas, media):
    await cenario.contrato("LTIP")
    await cenario.salvar(*(cenario.ocorrencia(i, gut_gravidade=n) for i, n in enumerate(notas, 1)))
    r = await api.get(f"/api/v1/edificacoes/{cenario.edificacao.id}/dashboard")
    assert r.status_code == 200, r.text
    (item,) = r.json()["gravidade_por_subsistema"]
    assert item["media_gravidade"] == media


# ---------------------------------------------------------------- (4) período


async def test_filtro_por_periodo_de_inicio(api, cenario):
    jan, fev, mar = [await cenario.contrato("RFO", date(2026, m, 10)) for m in (1, 2, 3)]
    sem_data = await cenario.contrato("RFO")

    async def listar(**periodo) -> tuple[set[str], int]:
        r = await api.get("/api/v1/contratos", params={"edificacao_id": str(cenario.edificacao.id), **periodo})
        assert r.status_code == 200, r.text
        return {i["id"] for i in r.json()["items"]}, r.json()["total"]

    def esperado(*contratos: Contrato) -> tuple[set[str], int]:
        return {str(c.id) for c in contratos}, len(contratos)

    assert await listar() == esperado(jan, fev, mar, sem_data)
    assert await listar(data_de="2026-02-10") == esperado(fev, mar)
    assert await listar(data_ate="2026-02-10") == esperado(jan, fev)
    assert await listar(data_de="2026-02-10", data_ate="2026-02-10") == esperado(fev)


@pytest.mark.parametrize(
    "periodo", [{"data_de": "2026-03-01", "data_ate": "2026-02-01"}, {"data_de": "31/12/2026"}]
)
async def test_periodo_invertido_ou_invalido_da_422(api, periodo):
    r = await api.get("/api/v1/contratos", params=periodo)
    assert r.status_code == 422, r.text


# ---------------------------------------------------------------- (5) índices


async def test_indices_existem_e_ha_uma_unica_head(cenario):
    async with _Sessao() as s:
        nomes = set((await s.scalars(text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'"))).all())
    assert {
        "ix_fotos_ocorrencia_id",
        "ix_fotos_visita_id",
        "ix_ocorrencias_inspecao_id",
        "ix_contratos_edificacao_id",
    } <= nomes
    assert len(ScriptDirectory.from_config(Config("alembic.ini")).get_heads()) == 1


# ---------------------------------------------------------------- (6) e-mail e vínculo


@pytest.fixture
def consulta_previa_cega(monkeypatch):
    """Simula a corrida: a consulta por e-mail ainda não enxerga a conta criada pelo outro pedido."""

    async def _nada(*_args):
        return None

    monkeypatch.setattr(conta_service, "buscar_por_email", _nada)


async def test_email_repetido_em_corrida_da_409(api, cenario, consulta_previa_cega):
    repetido = cenario.auditor.email.upper()
    outro = await cenario.salvar(
        Usuario(nome="Outra", email=cenario.email(), senha_hash="x", role="auxiliar")
    )
    respostas = [
        await api.post("/api/v1/auth/register", json={"nome": "A", "email": repetido, "senha": "senha-ficticia"}),
        await api.post("/api/v1/usuarios", json={"nome": "A", "email": repetido, "role": "auxiliar"}),
        await api.put(f"/api/v1/usuarios/{outro.id}", json={"email": repetido}),
    ]
    assert [r.status_code for r in respostas] == [409] * 3, [r.text for r in respostas]
    assert all(r.json()["detail"] == "Email já cadastrado." for r in respostas)


async def test_dois_usuarios_no_mesmo_responsavel_ao_mesmo_tempo(api, cenario):
    """Sem a trava, o segundo vínculo sobrescrevia o primeiro em silêncio."""
    alvo = await cenario.salvar(Responsavel(nome=f"T199 {cenario.marca} alvo", tipo="contratante"))
    primeiro = await cenario.salvar(Usuario(nome="C1", email=cenario.email(), senha_hash="x", role="cliente"))
    async with _Sessao() as s:
        await s.execute(update(Responsavel).where(Responsavel.id == alvo.id).values(usuario_id=primeiro.id))
        tarefa = asyncio.create_task(
            api.post(
                "/api/v1/usuarios",
                json={"nome": "C2", "email": cenario.email(), "role": "cliente", "responsavel_id": str(alvo.id)},
            )
        )
        await _esperando(tarefa)
        await s.commit()
    r = await tarefa
    assert r.status_code == 409, r.text
    async with _Sessao() as s:
        assert await s.scalar(select(Responsavel.usuario_id).where(Responsavel.id == alvo.id)) == primeiro.id
        # O usuário recusado não fica criado pela metade.
        assert await s.scalar(select(func.count()).where(Usuario.nome == "C2", Usuario.email.like(f"t199-{cenario.marca}-%"))) == 0


async def test_mesmo_usuario_em_dois_responsaveis_ao_mesmo_tempo(api, cenario):
    r1, r2 = [
        await cenario.salvar(Responsavel(nome=f"T199 {cenario.marca} r{i}", tipo="contratante")) for i in (1, 2)
    ]
    usuario = await cenario.salvar(Usuario(nome="C", email=cenario.email(), senha_hash="x", role="cliente"))
    async with _Sessao() as s:
        await s.execute(update(Responsavel).where(Responsavel.id == r1.id).values(usuario_id=usuario.id))
        tarefa = asyncio.create_task(
            api.put(f"/api/v1/usuarios/{usuario.id}", json={"responsavel_id": str(r2.id)})
        )
        await _esperando(tarefa)
        await s.commit()
    r = await tarefa
    assert r.status_code == 409, r.text
    async with _Sessao() as s:
        vinculados = await s.scalars(
            select(Responsavel.id).where(or_(Responsavel.id == r1.id, Responsavel.id == r2.id), Responsavel.usuario_id.is_not(None))
        )
        assert vinculados.all() == [r1.id]
