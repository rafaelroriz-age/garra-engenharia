"""Validações, avisos e limite de simultâneas da emissão (T197; RN-03, RN-08, RN-10, RN-12).

Storage e renderizador são fakes. Os testes marcados como integração exigem PostgreSQL migrado.
"""
import asyncio
import threading
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import delete, func, select

from app.api.v1.relatorios import get_renderizador_por_tipo, get_renderizador_rfo
from app.core.config import Settings
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import (
    Contrato,
    Edificacao,
    Foto,
    Inspecao,
    Ocorrencia,
    Relatorio,
    RelatorioConteudo,
    Responsavel,
    SistemaPredial,
    Usuario,
    Visita,
)
from app.services import relatorio_service
from app.services.relatorio_service import EMISSORES
from app.services.report_generator import conferencia as conf
from app.services.report_generator.limite_emissoes import (
    EmissaoOcupadaError,
    LimiteEmissoes,
    get_limite_emissoes,
)
from app.services.storage import get_storage_client
from tests.conftest import TestSessionLocal
from tests.test_relatorios_rfo_api import FakeRenderizador, FakeStorage

COM_OCORRENCIAS = ("LTIP", "RFIP", "VISTORIA_CAUTELAR", "VISTORIA_RESIDENCIAL")


# --- unidade: política por tipo e avisos ------------------------------------------------


def _oc(seq, *, nao_conforme=True, n_fotos=0):
    return conf.OcorrenciaConferida(uuid.uuid4(), seq, "Estrutura", nao_conforme, n_fotos)


def test_so_o_rfo_dispensa_foto_da_nao_conformidade():
    assert {tipo for tipo, e in EMISSORES.items() if not e.imprime_ocorrencias} == {"RFO"}
    assert all(EMISSORES[tipo].montar_avisos for tipo in ("RFO", *COM_OCORRENCIAS))


@pytest.mark.parametrize(
    ("situacao", "esperado"),
    [("NAO_CONFORME", True), ("Não Conforme", True), ("não-conforme", True), ("CONFORME", False), ("aberta", False),
     (None, False)],
)  # fmt: skip
def test_eh_nao_conforme_aceita_grafia_antiga(situacao, esperado):
    assert conf.eh_nao_conforme(situacao) is esperado


def test_conforme_sem_foto_nao_bloqueia():
    c = conf.Conferencia(ocorrencias=[_oc(1, nao_conforme=False), _oc(2, n_fotos=1), _oc(3)])
    assert [o.seq_numero for o in c.nao_conformes_sem_foto] == [3]


def test_avisos_rfo():
    assert conf.avisos_rfo({"visitas": [{}]}, conf.Conferencia()) == []
    avisos = conf.avisos_rfo({"visitas": []}, conf.Conferencia(ocorrencias=[_oc(1, n_fotos=1), _oc(2)]))
    assert len(avisos) == 3
    assert "sem nenhuma visita" in avisos[0]
    assert "não imprime as ocorrências" in avisos[1] and "nº 1, 2" in avisos[1]
    assert "sem foto" in avisos[2] and avisos[2].endswith("nº 2.")


def test_avisos_de_fotos_alem_da_primeira_so_em_ltip_e_rfip():
    c = conf.Conferencia(ocorrencias=[_oc(1, n_fotos=3), _oc(2, n_fotos=1), _oc(5, n_fotos=2)])
    for montar in (conf.avisos_ltip, conf.avisos_rfip):
        [aviso] = [a for a in montar({}, c) if "primeira foto" in a]
        assert "de fora: 3" in aviso and "nº 1, 5" in aviso
    for montar in (conf.avisos_vistoria_cautelar, conf.avisos_vistoria_residencial):
        assert not any("primeira foto" in a for a in montar({}, c))


def test_avisos_de_documentos_rn12():
    c = conf.Conferencia(
        documentos=[
            {"nome": "Projeto-Estrutural.pdf", "tipo": "projeto"},
            {"nome": "art-antiga.pdf", "tipo": "ART"},
            {"nome": "a.pdf", "tipo": "projeto"},  # radical curto não conta como citação
            {"nome": "drone.jpg", "tipo": "Imagem aérea"},
            {"nome": "frente.jpg", "tipo": "Fachada"},
            {"tipo": "sem nome"},
        ]
    )
    contexto = {"conteudo": {"levantamento": ["Foi analisado o projeto-estrutural da torre."]}, "assinatura_storage_key": "k"}
    assert conf.avisos_vistoria_cautelar(contexto, c) == [
        "Documentos técnicos cadastrados que o laudo não cita como analisados (RN-12): art-antiga.pdf; a.pdf."
    ]
    [aviso] = conf.avisos_vistoria_cautelar(contexto, conf.Conferencia())
    assert aviso.startswith("Nenhum documento técnico cadastrado")


def test_avisos_de_imagens_ausentes():
    vazia = conf.Conferencia(documentos=[{"nome": "projeto.pdf"}])
    residencial = conf.avisos_vistoria_residencial({"textos": {"s1": ["projeto.pdf"]}}, vazia)
    assert len(residencial) == 2 and "assinatura" in residencial[0] and "capa" in residencial[1]
    [ltip] = conf.avisos_ltip({"documentacao_analisada_paragrafos": ["projeto.pdf"]}, vazia)
    assert "imagem aérea" in ltip


def test_imagem_aerea_ilegivel_vira_aviso():
    contexto = {"imagem_aerea_storage_key": "docs/sumiu.jpg"}
    EMISSORES["LTIP"].anexar_do_storage(contexto, FakeStorage())
    [aviso] = contexto["avisos"]
    assert "Imagem aérea" in aviso and "docs/sumiu.jpg" not in aviso


# --- unidade: limite de simultâneas -------------------------------------------------------


def test_config_do_limite(monkeypatch):
    monkeypatch.delenv("RELATORIO_EMISSOES_SIMULTANEAS", raising=False)
    assert Settings(_env_file=None).relatorio_emissoes_simultaneas == 1
    monkeypatch.setenv("RELATORIO_EMISSOES_SIMULTANEAS", "0")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_limite_do_processo_usa_a_configuracao(monkeypatch):
    modulo = "app.services.report_generator.limite_emissoes.get_settings"
    monkeypatch.setattr(modulo, lambda: SimpleNamespace(relatorio_emissoes_simultaneas=3))
    get_limite_emissoes.cache_clear()
    try:
        limite = get_limite_emissoes()
        assert limite is get_limite_emissoes()
        assert [limite._vagas.acquire(blocking=False) for _ in range(4)] == [True, True, True, False]
    finally:
        get_limite_emissoes.cache_clear()


async def test_sem_vaga_recusa_e_depois_da_vaga_executa():
    limite = LimiteEmissoes(1, espera_segundos=0.05)
    liberar, iniciou = threading.Event(), threading.Event()

    def pesada():
        iniciou.set()
        assert liberar.wait(10)
        return "ok"

    primeira = asyncio.create_task(limite.executar(pesada))
    assert await asyncio.to_thread(iniciou.wait, 10)
    with pytest.raises(EmissaoOcupadaError) as erro:
        await limite.executar(lambda: None)
    assert erro.value.status_code == 503 and int(erro.value.headers["Retry-After"]) > 0
    liberar.set()
    assert await primeira == "ok"
    assert await limite.executar(lambda: 2) == 2


async def test_espera_curta_pela_vaga_funciona():
    limite = LimiteEmissoes(1, espera_segundos=10)
    liberar = threading.Event()
    primeira = asyncio.create_task(limite.executar(liberar.wait, 10))
    await asyncio.sleep(0)
    segunda = asyncio.create_task(limite.executar(lambda: "segunda"))
    await asyncio.sleep(0.2)
    assert not segunda.done()
    liberar.set()
    assert await primeira is True
    assert await segunda == "segunda"


async def test_erro_devolve_a_vaga():
    limite = LimiteEmissoes(1, espera_segundos=0)

    def falha():
        raise RuntimeError("x")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            await limite.executar(falha)


async def test_requisicao_cancelada_so_devolve_a_vaga_quando_a_geracao_termina():
    limite = LimiteEmissoes(1, espera_segundos=0)
    liberar, iniciou = threading.Event(), threading.Event()

    def pesada():
        iniciou.set()
        liberar.wait(10)

    tarefa = asyncio.create_task(limite.executar(pesada))
    assert await asyncio.to_thread(iniciou.wait, 10)
    tarefa.cancel()
    with pytest.raises(asyncio.CancelledError):
        await tarefa
    with pytest.raises(EmissaoOcupadaError):  # a thread ainda consome memória
        await limite.executar(lambda: None)
    liberar.set()
    assert await asyncio.to_thread(limite._vagas.acquire, True, 10)


# --- integração (PostgreSQL) ----------------------------------------------------------------


@pytest_asyncio.fixture
async def base():
    """Um contrato e uma inspeção por tipo, todos com os campos obrigatórios preenchidos."""
    sufixo = uuid.uuid4().hex[:8]
    async with TestSessionLocal() as s:
        auditor = Usuario(
            nome="Auditor T197", email=f"auditor-t197-{sufixo}@example.com",
            senha_hash=hash_password("senha-forte-123"), ativo=True, role="auditor",
        )  # fmt: skip
        fiscal = Responsavel(nome="Fiscal T197", tipo="fiscal", crea="123-GO")
        edificacao = Edificacao(
            nome=f"Ed. T197 {sufixo}", endereco="Rua Fictícia, 1", unidade_identificacao="101",
            documentos_tecnicos={"itens": [{"nome": "projeto-t197.pdf", "tipo": "projeto", "storage_key": "x"}]},
        )  # fmt: skip
        avaliado = SistemaPredial(nome=f"Avaliado T197 {sufixo}", ordem=901)
        esquecido = SistemaPredial(nome=f"Esquecido T197 {sufixo}", ordem=902)
        s.add_all([auditor, fiscal, edificacao, avaliado, esquecido])
        await s.commit()
        contratos = {
            tipo: Contrato(
                edificacao_id=edificacao.id, fiscal_id=fiscal.id, numero=f"CT-T197-{tipo}-{sufixo}",
                tipo_servico=tipo, status="em_andamento", data_inicio=date(2026, 1, 5), objeto="Objeto fictício",
                prazo_dias=60, art_fiscalizacao="ART-T197",
            )
            for tipo in ("RFO", *COM_OCORRENCIAS)
        }  # fmt: skip
        s.add_all(contratos.values())
        await s.commit()
        inspecoes = {
            tipo: Inspecao(contrato_id=c.id, tipo=tipo, status="em_andamento") for tipo, c in contratos.items()
        }
        s.add_all(inspecoes.values())
        await s.commit()
        s.add(
            RelatorioConteudo(
                inspecao_id=inspecoes["VISTORIA_CAUTELAR"].id, tipo="VISTORIA_CAUTELAR",
                dados={"parecer": "Parecer fictício."},
            )
        )  # fmt: skip
        await s.commit()
    ids = [i.id for i in inspecoes.values()]
    yield SimpleNamespace(
        auditor=auditor, avaliado=avaliado, esquecido=esquecido, inspecoes={t: i.id for t, i in inspecoes.items()}
    )
    async with TestSessionLocal() as s:
        ocorrencias = select(Ocorrencia.id).where(Ocorrencia.inspecao_id.in_(ids))
        await s.execute(delete(Relatorio).where(Relatorio.inspecao_id.in_(ids)))
        await s.execute(delete(RelatorioConteudo).where(RelatorioConteudo.inspecao_id.in_(ids)))
        await s.execute(delete(Foto).where(Foto.ocorrencia_id.in_(ocorrencias)))
        await s.execute(delete(Ocorrencia).where(Ocorrencia.inspecao_id.in_(ids)))
        await s.execute(delete(Visita).where(Visita.inspecao_id.in_(ids)))
        await s.execute(delete(Inspecao).where(Inspecao.id.in_(ids)))
        await s.execute(delete(Contrato).where(Contrato.id.in_([c.id for c in contratos.values()])))
        await s.execute(delete(Edificacao).where(Edificacao.id == edificacao.id))
        await s.execute(delete(SistemaPredial).where(SistemaPredial.id.in_([avaliado.id, esquecido.id])))
        await s.execute(delete(Responsavel).where(Responsavel.id == fiscal.id))
        await s.execute(delete(Usuario).where(Usuario.id == auditor.id))
        await s.commit()


@pytest.fixture
def api():
    storage, renderizador = FakeStorage(), FakeRenderizador()
    app.dependency_overrides[get_storage_client] = lambda: storage
    app.dependency_overrides[get_renderizador_rfo] = lambda: renderizador
    app.dependency_overrides[get_renderizador_por_tipo] = lambda: (lambda tipo: renderizador)
    yield TestClient(app), storage, renderizador
    for dep in (get_storage_client, get_renderizador_rfo, get_renderizador_por_tipo):
        app.dependency_overrides.pop(dep, None)


async def _ocorrencia(base, tipo, seq, storage=None, *, situacao="NAO_CONFORME", n_fotos=0) -> uuid.UUID:
    async with TestSessionLocal() as s:
        ocorrencia = Ocorrencia(
            inspecao_id=base.inspecoes[tipo], sistema_id=base.avaliado.id, situacao=situacao,
            classificacao="ANOMALIA", seq_numero=seq, descricao="Ocorrência fictícia.",
        )  # fmt: skip
        s.add(ocorrencia)
        await s.flush()
        for ordem in range(1, n_fotos + 1):
            chave = f"fotos/t197-{uuid.uuid4()}.jpg"
            storage.objetos[chave] = b"\xff\xd8 fake"
            s.add(Foto(ocorrencia_id=ocorrencia.id, storage_key=chave, origem="upload", legenda="Foto", ordem=ordem))
        await s.commit()
        return ocorrencia.id


def _emitir(client, base, tipo):
    token = create_access_token(subject=str(base.auditor.id))
    return client.post(
        f"/api/v1/inspecoes/{base.inspecoes[tipo]}/relatorios/{tipo}", headers={"Authorization": f"Bearer {token}"}
    )


@pytest.mark.parametrize("tipo", COM_OCORRENCIAS)
async def test_nao_conforme_sem_foto_retorna_422(api, base, tipo):
    client, storage, renderizador = api
    sem_foto = await _ocorrencia(base, tipo, 1)
    await _ocorrencia(base, tipo, 2, storage, n_fotos=1)
    await _ocorrencia(base, tipo, 3, situacao="CONFORME")
    outra = await _ocorrencia(base, tipo, 4)

    response = _emitir(client, base, tipo)

    assert response.status_code == 422, response.text
    corpo = response.json()
    assert corpo["type"].endswith(f"/{tipo.lower()}-contexto-incompleto")
    assert "nº 1, 4" in corpo["detail"]
    assert [(e["field"], e["ocorrencia_id"]) for e in corpo["errors"]] == [
        ("ocorrencias.1.fotos", str(sem_foto)), ("ocorrencias.4.fotos", str(outra))
    ]  # fmt: skip
    assert "RN-08" in corpo["errors"][0]["message"]
    assert renderizador.chamadas == []
    assert not any(chave.startswith("relatorios/") for chave in storage.objetos)


async def test_422_junta_campos_e_fotos_pendentes(api, base):
    client, _, _ = api
    await _ocorrencia(base, "VISTORIA_CAUTELAR", 1)
    async with TestSessionLocal() as s:
        await s.execute(delete(RelatorioConteudo).where(RelatorioConteudo.inspecao_id == base.inspecoes["VISTORIA_CAUTELAR"]))
        await s.commit()
    response = _emitir(client, base, "VISTORIA_CAUTELAR")
    assert response.status_code == 422
    assert [e["field"] for e in response.json()["errors"]] == ["complementos.parecer_tecnico", "ocorrencias.1.fotos"]


@pytest.mark.parametrize("tipo", COM_OCORRENCIAS)
async def test_emissao_com_fotos_devolve_avisos(api, base, tipo):
    client, storage, _ = api
    await _ocorrencia(base, tipo, 1, storage, n_fotos=2)
    await _ocorrencia(base, tipo, 2, situacao="CONFORME")

    response = _emitir(client, base, tipo)

    assert response.status_code == 201, response.text
    avisos = response.json()["avisos"]
    [sistemas] = [a for a in avisos if "RN-10" in a]
    assert base.esquecido.nome in sistemas and base.avaliado.nome not in sistemas
    assert any("primeira foto" in a for a in avisos) is (tipo in ("LTIP", "RFIP"))
    # O LTIP cita sozinho os documentos do cadastro; as vistorias só quando o auditor escreve.
    assert any("projeto-t197.pdf" in a for a in avisos) is tipo.startswith("VISTORIA")
    assert any("sem assinatura" in a for a in avisos) is tipo.startswith("VISTORIA")
    assert any("imagem aérea" in a for a in avisos) is (tipo == "LTIP")
    assert any("capa" in a for a in avisos) is (tipo == "VISTORIA_RESIDENCIAL")


async def test_rfo_so_avisa(api, base):
    client, _, _ = api
    await _ocorrencia(base, "RFO", 1)
    response = _emitir(client, base, "RFO")
    assert response.status_code == 201, response.text
    avisos = response.json()["avisos"]
    assert len(avisos) == 3
    assert "visita" in avisos[0] and "não imprime" in avisos[1] and "sem foto" in avisos[2]


async def test_rfo_com_visita_e_sem_ocorrencia_nao_avisa(api, base):
    client, _, _ = api
    async with TestSessionLocal() as s:
        s.add(Visita(inspecao_id=base.inspecoes["RFO"], data=date(2026, 1, 15), seq_numero=1))
        await s.commit()
    assert _emitir(client, base, "RFO").json()["avisos"] == []


async def test_emissao_em_andamento_retorna_503_com_retry_after(api, base, monkeypatch):
    client, storage, renderizador = api
    limite = LimiteEmissoes(1, espera_segundos=0.05)
    monkeypatch.setattr(relatorio_service, "get_limite_emissoes", lambda: limite)
    limite._vagas.acquire()

    response = _emitir(client, base, "RFO")

    assert response.status_code == 503
    assert int(response.headers["Retry-After"]) > 0
    assert response.json()["type"].endswith("/emissao-em-andamento")
    assert renderizador.chamadas == [] and storage.objetos == {}
    async with TestSessionLocal() as s:
        consulta = select(func.count()).select_from(Relatorio).where(Relatorio.inspecao_id == base.inspecoes["RFO"])
        assert (await s.execute(consulta)).scalar_one() == 0

    limite._vagas.release()
    assert _emitir(client, base, "RFO").json()["versao"] == "V01"


async def test_geracao_roda_sem_transacao_aberta(base):
    em_transacao = []

    async with TestSessionLocal() as s:

        class Renderizador(FakeRenderizador):
            def gerar_pdf(self, contexto, fotos_bytes):
                em_transacao.append(s.in_transaction())
                return super().gerar_pdf(contexto, fotos_bytes)

            def gerar_docx(self, contexto, fotos_bytes):
                em_transacao.append(s.in_transaction())
                return super().gerar_docx(contexto, fotos_bytes)

        relatorio = await relatorio_service.emitir_relatorio(
            s, base.inspecoes["RFO"], "RFO", FakeStorage(), Renderizador()
        )
        assert relatorio.versao == "V01"
    assert em_transacao == [False, False]
