"""Trilha de auditoria das gravações (GT181; contrato revisado cláusula 8.3; análise A-96).

Para cada ação (criar, alterar, excluir, aprovar, emitir) confere o evento gravado em
`eventos_auditoria`: usuário, entidade, ação e diff `{campo: [anterior, novo]}`. Erro de validação
não grava evento. Storage, renderizador e IA são fakes (sem MinIO, WeasyPrint nem DeepSeek); exige o
PostgreSQL de 05_infra/docker-compose.yml (localhost:5433), com `alembic upgrade head` aplicado.
"""
import asyncio
import uuid
from datetime import date

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import ConflictError, DomainError
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import (
    ChamadaIA,
    Contrato,
    ContratoExecutor,
    ContratoNbr,
    Edificacao,
    EventoAuditoria,
    Foto,
    Inspecao,
    Ocorrencia,
    PromptIA,
    Relatorio,
    Responsavel,
    SistemaPredial,
    Usuario,
    Visita,
    VisitaMaoObra,
    VisitaMedicao,
)
from app.schemas.contrato import ContratoCreatePayload, ContratoUpdatePayload
from app.schemas.ocorrencia import OcorrenciaCreate
from app.schemas.visita import VisitaCreatePayload, VisitaUpdatePayload
from app.schemas.visita_mao_obra import VisitaMaoObraCreatePayload
from app.schemas.visita_medicao import VisitaMedicaoCreatePayload
from app.services import (
    auditoria_service,
    contrato_service,
    foto_service,
    ocorrencia_service,
    prompt_ia_service,
    relatorio_service,
    visita_service,
)
from app.services.legenda_ia import FakeLegendaIAClient
from app.services.relatorio_service import EMISSORES, Emissor, registrar_emissor
from tests.test_relatorios_rfo_api import FakeRenderizador, FakeStorage

_settings = get_settings()
_engine = create_async_engine(_settings.database_url, poolclass=NullPool, future=True)
_Session = async_sessionmaker(bind=_engine, expire_on_commit=False)

TIPO_EMISSOR_TESTE = "AUDT"


async def _override_get_db():
    async with _Session() as session:
        yield session


@pytest.fixture
def client():
    anterior = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(app)
    if anterior is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = anterior


def _rodar(corrotina):
    """Roda a corrotina num loop próprio, sem trocar o loop global (o pytest-asyncio usa um por sessão)."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(corrotina)
    finally:
        loop.close()


async def _eventos(entidade_id: uuid.UUID) -> list[EventoAuditoria]:
    async with _Session() as session:
        resultado = await session.execute(
            select(EventoAuditoria)
            .where(EventoAuditoria.entidade_id == entidade_id)
            .order_by(EventoAuditoria.ocorrido_em, EventoAuditoria.acao)
        )
        return list(resultado.scalars().all())


async def _eventos_do_usuario(usuario_id: uuid.UUID) -> int:
    async with _Session() as session:
        resultado = await session.execute(
            select(EventoAuditoria.id).where(EventoAuditoria.usuario_id == usuario_id)
        )
        return len(resultado.all())


def _unico(eventos: list[EventoAuditoria], acao: str) -> EventoAuditoria:
    achados = [evento for evento in eventos if evento.acao == acao]
    assert len(achados) == 1, [(e.acao, e.alteracoes) for e in eventos]
    return achados[0]


@pytest_asyncio.fixture
async def base():
    """Auditor, fiscal e sistema predial; na saída apaga tudo o que o teste criou (eventos inclusive)."""
    sufixo = uuid.uuid4().hex[:10]
    async with _Session() as session:
        usuario = Usuario(
            nome="Auditor GT181", email=f"gt181-{sufixo}@garra-engenharia.com.br",
            senha_hash=hash_password("senha-forte"), ativo=True, role="auditor",
        )
        fiscal = Responsavel(nome="Eng. Fiscal GT181", tipo="fiscal", crea="181181-GO")
        sistema = SistemaPredial(nome=f"Sistema GT181 {sufixo}", ordem=981)
        session.add_all([usuario, fiscal, sistema])
        await session.commit()
    ctx = {
        "usuario": usuario,
        "fiscal_id": fiscal.id,
        "sistema_id": sistema.id,
        "sufixo": sufixo,
        "edificacoes": [],
        "prompts": [],
    }
    yield ctx

    async with _Session() as session:
        edificacoes = ctx["edificacoes"]
        contratos = select(Contrato.id).where(Contrato.edificacao_id.in_(edificacoes))
        inspecoes = select(Inspecao.id).where(Inspecao.contrato_id.in_(contratos))
        ocorrencias = select(Ocorrencia.id).where(Ocorrencia.inspecao_id.in_(inspecoes))
        visitas = select(Visita.id).where(Visita.inspecao_id.in_(inspecoes))
        await session.execute(delete(EventoAuditoria).where(EventoAuditoria.usuario_id == usuario.id))
        await session.execute(delete(ChamadaIA).where(ChamadaIA.usuario_id == usuario.id))
        await session.execute(delete(ChamadaIA).where(ChamadaIA.prompt_ia_id.in_(ctx["prompts"])))
        await session.execute(delete(Foto).where(Foto.ocorrencia_id.in_(ocorrencias)))
        await session.execute(delete(Foto).where(Foto.visita_id.in_(visitas)))
        await session.execute(delete(PromptIA).where(PromptIA.id.in_(ctx["prompts"])))
        await session.execute(delete(Ocorrencia).where(Ocorrencia.inspecao_id.in_(inspecoes)))
        await session.execute(delete(VisitaMaoObra).where(VisitaMaoObra.visita_id.in_(visitas)))
        await session.execute(delete(VisitaMedicao).where(VisitaMedicao.visita_id.in_(visitas)))
        await session.execute(delete(Visita).where(Visita.inspecao_id.in_(inspecoes)))
        await session.execute(delete(Relatorio).where(Relatorio.inspecao_id.in_(inspecoes)))
        await session.execute(delete(Inspecao).where(Inspecao.contrato_id.in_(contratos)))
        await session.execute(delete(ContratoExecutor).where(ContratoExecutor.contrato_id.in_(contratos)))
        await session.execute(delete(ContratoNbr).where(ContratoNbr.contrato_id.in_(contratos)))
        await session.execute(delete(Contrato).where(Contrato.edificacao_id.in_(edificacoes)))
        await session.execute(delete(Edificacao).where(Edificacao.id.in_(edificacoes)))
        await session.execute(delete(Responsavel).where(Responsavel.id == ctx["fiscal_id"]))
        await session.execute(delete(SistemaPredial).where(SistemaPredial.id == ctx["sistema_id"]))
        await session.execute(delete(Usuario).where(Usuario.id == usuario.id))
        await session.commit()


async def _nova_edificacao(base) -> Edificacao:
    async with _Session() as session:
        edificacao = Edificacao(nome=f"Ed. GT181 {base['sufixo']}", endereco="Rua da Trilha, 181")
        session.add(edificacao)
        await session.commit()
    base["edificacoes"].append(edificacao.id)
    return edificacao


def _payload_contrato(base, edificacao_id: uuid.UUID, **extra) -> dict:
    return {
        "edificacao_id": edificacao_id,
        "fiscal_id": base["fiscal_id"],
        "numero": f"CT-GT181-{uuid.uuid4().hex[:8]}",
        "tipo_servico": "RFO",
        "art_fiscalizacao": "ART-181",
        "executores": [
            {
                "responsavel_legal_id": base["fiscal_id"], "razao_social": "Executora GT181",
                "cnpj": "00.000.000/0001-81", "art_execucao": "ART-EXEC-181",
            }
        ],
        **extra,
    }


async def _novo_contrato(base) -> Contrato:
    edificacao = await _nova_edificacao(base)
    async with _Session() as session:
        return await contrato_service.criar(
            session, ContratoCreatePayload(**_payload_contrato(base, edificacao.id)), usuario_id=base["usuario"].id
        )


def _payload_ocorrencia(base, inspecao_id: uuid.UUID, **extra) -> OcorrenciaCreate:
    dados = {
        "inspecao_id": inspecao_id, "sistema_id": base["sistema_id"], "situacao": "NAO_CONFORME",
        "classificacao": "ANOMALIA", "tipo_anomalia": "Endógena", "grau_risco": "MEDIO",
        "descricao": "Fissura no pilar P1",
    }
    dados.update(extra)
    return OcorrenciaCreate(**dados)


# --------------------------------------------------------------------------- unidades


def test_snapshot_exclui_senha_hash_e_id():
    usuario = Usuario(id=uuid.uuid4(), nome="X", email="x@y.z", senha_hash="segredo", ativo=True, role="auditor")
    retrato = auditoria_service.snapshot(usuario)
    assert "senha_hash" not in retrato and "id" not in retrato
    assert retrato["nome"] == "X" and retrato["role"] == "auditor"


def test_calcular_diff_so_campos_alterados():
    diff = auditoria_service.calcular_diff({"a": 1, "b": "x", "c": None}, {"a": 1, "b": "y", "d": 2})
    assert diff == {"b": ["x", "y"], "d": [None, 2]}


def test_registrar_rejeita_acao_desconhecida():
    with pytest.raises(ValueError):
        auditoria_service.registrar(object(), acao="apagar", objeto=object(), usuario_id=None)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- edificação (via API)


def test_edificacao_criar_e_alterar_via_api_grava_usuario_do_token(base, client):
    usuario = base["usuario"]
    cabecalho = {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}
    nome = f"Ed. API GT181 {base['sufixo']}"

    criada = client.post("/api/v1/edificacoes", json={"nome": nome, "endereco": "Rua A, 1"}, headers=cabecalho)
    assert criada.status_code == 201, criada.text
    edificacao_id = uuid.UUID(criada.json()["id"])
    base["edificacoes"].append(edificacao_id)

    alterada = client.put(
        f"/api/v1/edificacoes/{edificacao_id}",
        json={"nome": nome + " (rev)", "endereco": "Rua A, 1"},
        headers=cabecalho,
    )
    assert alterada.status_code == 200, alterada.text
    # PUT idêntico: nada mudou, nenhum evento novo.
    igual = client.put(
        f"/api/v1/edificacoes/{edificacao_id}",
        json={"nome": nome + " (rev)", "endereco": "Rua A, 1"},
        headers=cabecalho,
    )
    assert igual.status_code == 200, igual.text

    eventos = _rodar(_eventos(edificacao_id))
    assert [e.acao for e in eventos] == ["criar", "alterar"]
    criar, alterar = eventos
    assert criar.usuario_id == usuario.id and criar.entidade == "edificacoes" and criar.origem == "web"
    assert criar.alteracoes["nome"] == [None, nome]
    assert criar.alteracoes["endereco"] == [None, "Rua A, 1"]
    assert "id" not in criar.alteracoes
    assert alterar.usuario_id == usuario.id
    assert alterar.alteracoes == {"nome": [nome, nome + " (rev)"]}


def test_edificacao_invalida_via_api_nao_grava_evento(base, client):
    usuario = base["usuario"]
    cabecalho = {"Authorization": f"Bearer {create_access_token(subject=str(usuario.id))}"}
    resposta = client.post(
        "/api/v1/edificacoes", json={"nome": "Ed. inválida", "endereco": "Rua B", "uf": "goias"}, headers=cabecalho
    )
    assert resposta.status_code == 422
    assert _rodar(_eventos_do_usuario(usuario.id)) == 0


# --------------------------------------------------------------------------- contrato


@pytest.mark.asyncio
async def test_contrato_criar_e_alterar(base):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)

    async with _Session() as session:
        payload = _payload_contrato(base, contrato.edificacao_id, numero=contrato.numero, objeto="Fiscalização GT181")
        await contrato_service.atualizar(session, contrato.id, ContratoUpdatePayload(**payload), usuario_id=usuario_id)

    eventos = await _eventos(contrato.id)
    criar = _unico(eventos, "criar")
    assert criar.entidade == "contratos" and criar.usuario_id == usuario_id
    assert criar.alteracoes["numero"] == [None, contrato.numero]
    assert criar.alteracoes["art_fiscalizacao"] == [None, "ART-181"]
    alterar = _unico(eventos, "alterar")
    assert alterar.usuario_id == usuario_id
    assert alterar.alteracoes == {"objeto": [None, "Fiscalização GT181"]}


@pytest.mark.asyncio
async def test_contrato_invalido_nao_grava_evento(base):
    edificacao = await _nova_edificacao(base)
    payload = ContratoCreatePayload(**_payload_contrato(base, edificacao.id, art_fiscalizacao="   "))
    async with _Session() as session:
        with pytest.raises(DomainError):
            await contrato_service.criar(session, payload, usuario_id=base["usuario"].id)
    assert await _eventos_do_usuario(base["usuario"].id) == 0


# --------------------------------------------------------------------------- visita e itens


@pytest.mark.asyncio
async def test_visita_e_itens_criar_alterar_excluir(base):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)
    inspecao_id = contrato.inspecao.id

    async with _Session() as session:
        visita = await visita_service.criar_visita(
            session, inspecao_id, VisitaCreatePayload(data=date(2026, 11, 2), servicos_executados="Concretagem"),
            criado_por_id=usuario_id,
        )
    async with _Session() as session:
        await visita_service.atualizar_visita(
            session, visita.id, VisitaUpdatePayload(observacoes="Chuva à tarde"), usuario_id=usuario_id
        )
    async with _Session() as session:
        mao_obra = await visita_service.adicionar_mao_obra(
            session, visita.id, VisitaMaoObraCreatePayload(funcao="Pedreiro", quantidade=3), usuario_id=usuario_id
        )
    async with _Session() as session:
        await visita_service.atualizar_mao_obra(
            session, visita.id, mao_obra.id, VisitaMaoObraCreatePayload(funcao="Pedreiro", quantidade=4),
            usuario_id=usuario_id,
        )
    async with _Session() as session:
        await visita_service.remover_mao_obra(session, visita.id, mao_obra.id, usuario_id=usuario_id)
    async with _Session() as session:
        medicao = await visita_service.adicionar_medicao(
            session, visita.id, VisitaMedicaoCreatePayload(descricao="Laje", quantidade=12.5, unidade="m3"),
            usuario_id=usuario_id,
        )

    eventos_visita = await _eventos(visita.id)
    criar = _unico(eventos_visita, "criar")
    assert criar.entidade == "visitas" and criar.usuario_id == usuario_id
    assert criar.alteracoes["data"] == [None, "2026-11-02"]
    assert criar.alteracoes["seq_numero"] == [None, 1]
    assert _unico(eventos_visita, "alterar").alteracoes == {"observacoes": [None, "Chuva à tarde"]}

    eventos_item = await _eventos(mao_obra.id)
    assert [e.acao for e in eventos_item] == ["criar", "alterar", "excluir"]
    assert all(e.entidade == "visita_mao_obras" and e.usuario_id == usuario_id for e in eventos_item)
    assert eventos_item[1].alteracoes == {"quantidade": [3, 4]}
    assert eventos_item[2].alteracoes["quantidade"] == [4, None]
    assert eventos_item[2].alteracoes["funcao"] == ["Pedreiro", None]
    assert _unico(await _eventos(medicao.id), "criar").alteracoes["unidade"] == [None, "m3"]


@pytest.mark.asyncio
async def test_visita_em_data_repetida_nao_grava_evento(base):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)
    dados = VisitaCreatePayload(data=date(2026, 11, 3), servicos_executados="Alvenaria")
    async with _Session() as session:
        await visita_service.criar_visita(session, contrato.inspecao.id, dados, criado_por_id=usuario_id)
    antes = await _eventos_do_usuario(usuario_id)
    async with _Session() as session:
        with pytest.raises(ConflictError):
            await visita_service.criar_visita(session, contrato.inspecao.id, dados, criado_por_id=usuario_id)
    assert await _eventos_do_usuario(usuario_id) == antes


# --------------------------------------------------------------------------- ocorrência


@pytest.mark.asyncio
async def test_ocorrencia_criar_alterar_excluir(base):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)
    inspecao_id = contrato.inspecao.id
    descricao_longa = "Fissura diagonal no pilar P1 " * 80  # texto longo vai inteiro (é a prova)

    async with _Session() as session:
        ocorrencia = await ocorrencia_service.criar(
            session, inspecao_id=inspecao_id, dados=_payload_ocorrencia(base, inspecao_id), criado_por_id=usuario_id
        )
    async with _Session() as session:
        await ocorrencia_service.atualizar(
            session, ocorrencia.id,
            _payload_ocorrencia(base, inspecao_id, descricao=descricao_longa, grau_risco="CRITICO"),
            usuario_id=usuario_id,
        )
    async with _Session() as session:
        await ocorrencia_service.remover(session, ocorrencia.id, usuario_id=usuario_id)

    eventos = await _eventos(ocorrencia.id)
    assert [e.acao for e in eventos] == ["criar", "alterar", "excluir"]
    assert all(e.entidade == "ocorrencias" and e.usuario_id == usuario_id for e in eventos)
    assert eventos[0].alteracoes["situacao"] == [None, "NAO_CONFORME"]
    assert eventos[0].alteracoes["prioridade"] == [None, 3]
    alterar = eventos[1].alteracoes
    assert alterar["descricao"] == ["Fissura no pilar P1", descricao_longa]
    assert alterar["grau_risco"] == ["MEDIO", "CRITICO"]
    assert alterar["prioridade"] == [3, 5]
    assert eventos[2].alteracoes["descricao"] == [descricao_longa, None]


@pytest.mark.asyncio
async def test_ocorrencia_invalida_nao_grava_evento(base):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)
    antes = await _eventos_do_usuario(usuario_id)
    inspecao_id = contrato.inspecao.id
    async with _Session() as session:
        with pytest.raises(DomainError):
            await ocorrencia_service.criar(
                session, inspecao_id=inspecao_id, dados=_payload_ocorrencia(base, inspecao_id, situacao="TALVEZ"),
                criado_por_id=usuario_id,
            )
    assert await _eventos_do_usuario(usuario_id) == antes


# --------------------------------------------------------------------------- foto e legenda IA


@pytest.mark.asyncio
async def test_foto_criar_legenda_ia_aprovar_alterar_excluir(base, monkeypatch):
    usuario = base["usuario"]
    contrato = await _novo_contrato(base)
    inspecao_id = contrato.inspecao.id
    async with _Session() as session:
        ocorrencia = await ocorrencia_service.criar(
            session, inspecao_id=inspecao_id, dados=_payload_ocorrencia(base, inspecao_id), criado_por_id=usuario.id
        )
    nome_prompt = f"teste-gt181-{base['sufixo']}"
    monkeypatch.setattr(foto_service, "PROMPT_LEGENDA_IA_NOME", nome_prompt)
    async with _Session() as session:
        prompt = await prompt_ia_service.criar_versao(session, nome=nome_prompt, conteudo=f"Legende a foto [{nome_prompt}]")
        await prompt_ia_service.ativar(session, prompt.id)
    base["prompts"].append(prompt.id)

    storage_key = f"fotos/{uuid.uuid4()}.jpg"
    storage = FakeStorage({storage_key: b"jpeg"})
    async with _Session() as session:
        foto = await foto_service.vincular_a_ocorrencia(
            session, ocorrencia.id, storage, storage_key=storage_key, legenda=None, ordem=1, origem="upload_manual",
            criado_por_id=usuario.id,
        )
    async with _Session() as session:
        await foto_service.gerar_legenda_ia(
            session, foto.id, storage, FakeLegendaIAClient(), {"legenda_bruta": "fissura no pilar"},
            usuario_id=usuario.id,
        )
    async with _Session() as session:
        aprovada = await foto_service.atualizar(session, foto.id, {"aprovar_legenda_ia": True}, usuario=usuario)
    async with _Session() as session:
        await foto_service.atualizar(session, foto.id, {"ordem": 2}, usuario=usuario)
    async with _Session() as session:
        await foto_service.remover(session, foto.id, storage, usuario=usuario)

    eventos = await _eventos(foto.id)
    assert [e.acao for e in eventos] == ["criar", "alterar", "aprovar", "alterar", "excluir"]
    assert all(e.entidade == "fotos" and e.usuario_id == usuario.id for e in eventos)
    criar, legenda_ia, aprovar, ordem, excluir = eventos
    assert criar.alteracoes["storage_key"] == [None, storage_key]
    assert legenda_ia.alteracoes["status_validacao_ia"] == [None, "rascunho"]
    assert legenda_ia.alteracoes["legenda_bruta"] == [None, "fissura no pilar"]
    assert legenda_ia.alteracoes["legenda_ia_sugerida"][1] == aprovada.legenda
    assert "legenda" not in legenda_ia.alteracoes  # a geração nunca mexe na legenda
    assert aprovar.alteracoes["status_validacao_ia"] == ["rascunho", "aprovada"]
    assert aprovar.alteracoes["aprovado_por_id"] == [None, str(usuario.id)]
    assert aprovar.alteracoes["legenda"] == [None, aprovada.legenda]
    assert aprovar.alteracoes["aprovado_em"][0] is None and aprovar.alteracoes["aprovado_em"][1]
    assert ordem.alteracoes == {"ordem": [1, 2]}
    assert excluir.alteracoes["storage_key"] == [storage_key, None]


@pytest.mark.asyncio
async def test_aprovar_foto_sem_sugestao_nao_grava_evento(base):
    usuario = base["usuario"]
    contrato = await _novo_contrato(base)
    inspecao_id = contrato.inspecao.id
    async with _Session() as session:
        ocorrencia = await ocorrencia_service.criar(
            session, inspecao_id=inspecao_id, dados=_payload_ocorrencia(base, inspecao_id), criado_por_id=usuario.id
        )
    storage_key = f"fotos/{uuid.uuid4()}.jpg"
    async with _Session() as session:
        foto = await foto_service.vincular_a_ocorrencia(
            session, ocorrencia.id, FakeStorage({storage_key: b"jpeg"}), storage_key=storage_key, legenda=None,
            ordem=None, origem="upload_manual", criado_por_id=usuario.id,
        )
    antes = len(await _eventos(foto.id))
    async with _Session() as session:
        with pytest.raises(DomainError):
            await foto_service.atualizar(session, foto.id, {"aprovar_legenda_ia": True}, usuario=usuario)
    assert len(await _eventos(foto.id)) == antes == 1


# --------------------------------------------------------------------------- emissão de relatório


@pytest.fixture
def emissor_teste():
    async def _contexto(_db, inspecao_id):
        return {"inspecao": {"id": str(inspecao_id)}}

    emissor = registrar_emissor(
        TIPO_EMISSOR_TESTE,
        Emissor(
            tipo=TIPO_EMISSOR_TESTE, montar_contexto=_contexto, validar_contexto=lambda ctx: [],
            extrair_fotos=lambda ctx: set(), pipeline="pipeline_que_nao_existe",
        ),
    )
    yield emissor
    EMISSORES.pop(TIPO_EMISSOR_TESTE, None)


@pytest.mark.asyncio
async def test_emitir_relatorio_grava_evento_emitir(base, emissor_teste):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)
    async with _Session() as session:
        await session.execute(
            update(Inspecao).where(Inspecao.id == contrato.inspecao.id).values(tipo=TIPO_EMISSOR_TESTE)
        )
        await session.commit()

    async with _Session() as session:
        relatorio = await relatorio_service.emitir_relatorio(
            session, contrato.inspecao.id, TIPO_EMISSOR_TESTE, FakeStorage(), FakeRenderizador(), usuario_id=usuario_id
        )

    evento = _unico(await _eventos(relatorio.id), "emitir")
    assert evento.entidade == "relatorios" and evento.usuario_id == usuario_id
    assert evento.alteracoes["versao"] == [None, relatorio.versao]
    assert evento.alteracoes["status"] == [None, relatorio.status]
    assert evento.alteracoes["pdf_sha256"] == [None, relatorio.pdf_sha256]


@pytest.mark.asyncio
async def test_emissao_em_inspecao_de_outro_tipo_nao_grava_evento(base, emissor_teste):
    usuario_id = base["usuario"].id
    contrato = await _novo_contrato(base)
    antes = await _eventos_do_usuario(usuario_id)
    async with _Session() as session:
        with pytest.raises(ConflictError):
            await relatorio_service.emitir_relatorio(
                session, contrato.inspecao.id, TIPO_EMISSOR_TESTE, FakeStorage(), FakeRenderizador(),
                usuario_id=usuario_id,
            )
    assert await _eventos_do_usuario(usuario_id) == antes


# --------------------------------------------------------------------------- atomicidade


@pytest.mark.asyncio
async def test_rollback_descarta_evento_armado(base):
    edificacao = await _nova_edificacao(base)
    async with _Session() as session:
        objeto = await session.get(Edificacao, edificacao.id)
        antes = auditoria_service.snapshot(objeto)
        objeto.nome = "Nome que não vai ficar"
        auditoria_service.registrar(session, acao="alterar", objeto=objeto, antes=antes, usuario_id=base["usuario"].id)
        await session.rollback()
        await session.commit()  # nada armado: não grava evento nem a mudança
    assert await _eventos(edificacao.id) == []
