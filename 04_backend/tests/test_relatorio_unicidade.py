"""Unicidade de (inspecao_id, tipo, versao) em `relatorios` (DEC-48 P3).

Roda contra o PostgreSQL real do `05_infra/docker-compose.yml`.
"""
import asyncio
import threading
import time
from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Contrato, Edificacao, Inspecao, Relatorio, Responsavel
from app.services import relatorio_service
from app.services.relatorio_service import TIPO_RFO, chave_relatorio, emitir_relatorio
from app.services.report_generator.limite_emissoes import LimiteEmissoes
from tests.conftest import TestSessionLocal
from tests.test_relatorios_rfo_api import FakeRenderizador, FakeStorage


@pytest_asyncio.fixture
async def inspecao(db_session: AsyncSession):
    ed = Edificacao(
        nome="Ed. Unicidade", endereco="Rua X, 1", cep="12345-000", tipologia="Residencial",
        sistema_construtivo="Concreto armado", area_total_m2=100.0, documentos_tecnicos={},
    )
    resp = Responsavel(nome="Eng. Teste", tipo="fiscal", crea="1-SP")
    db_session.add_all([ed, resp])
    await db_session.commit()
    ct = Contrato(edificacao_id=ed.id, fiscal_id=resp.id, numero="CT-UNQ/2026",
                  tipo_servico="Fiscalização", status="ativo",
                  objeto="Reforma", data_inicio=date(2026, 1, 5), prazo_dias=60,
                  art_fiscalizacao="ART-UNQ")
    db_session.add(ct)
    await db_session.commit()
    insp = Inspecao(contrato_id=ct.id, tipo="RFO", status="em_andamento")
    db_session.add(insp)
    await db_session.commit()
    ids = (insp.id, ct.id, resp.id, ed.id)
    yield insp
    # Após o rollback os objetos expiram; `session.delete(obj)` tentaria lazy-load das
    # relações fora do greenlet (MissingGreenlet). Apaga por id, na ordem das FKs.
    await db_session.rollback()
    insp_id, ct_id, resp_id, ed_id = ids
    await db_session.execute(delete(Relatorio).where(Relatorio.inspecao_id == insp_id))
    await db_session.execute(delete(Inspecao).where(Inspecao.id == insp_id))
    await db_session.execute(delete(Contrato).where(Contrato.id == ct_id))
    await db_session.execute(delete(Responsavel).where(Responsavel.id == resp_id))
    await db_session.execute(delete(Edificacao).where(Edificacao.id == ed_id))
    await db_session.commit()


def _rel(insp, tipo="RFO", versao="V01"):
    return Relatorio(inspecao_id=insp.id, tipo=tipo, versao=versao, status="emitido")


async def test_duplicata_levanta_integrity_error(db_session: AsyncSession, inspecao):
    db_session.add(_rel(inspecao))
    await db_session.commit()
    db_session.add(_rel(inspecao))
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


async def test_versoes_e_tipos_diferentes_coexistem(db_session: AsyncSession, inspecao):
    db_session.add_all([_rel(inspecao, "RFO", "V01"), _rel(inspecao, "RFO", "V02"),
                        _rel(inspecao, "LTIP", "V01")])
    await db_session.commit()


async def _emitir(inspecao_id, storage, renderizador) -> str:
    """Uma emissão do RFO em sessão própria (como cada request da API)."""
    async with TestSessionLocal() as db:
        relatorio = await emitir_relatorio(db, inspecao_id, TIPO_RFO, storage, renderizador)
        return relatorio.versao


async def _conferir_v01_v02(db: AsyncSession, inspecao_id, storage: FakeStorage) -> None:
    consulta = select(Relatorio.versao).where(
        Relatorio.inspecao_id == inspecao_id, Relatorio.tipo == TIPO_RFO
    )
    assert sorted((await db.execute(consulta)).scalars().all()) == ["V01", "V02"]
    assert sorted(storage.objetos) == sorted(
        chave_relatorio(inspecao_id, versao, extensao)
        for versao in ("V01", "V02")
        for extensao in ("pdf", "docx")
    )


async def test_emissao_sequencial_dupla_gera_v01_v02(db_session: AsyncSession, inspecao):
    storage, renderizador = FakeStorage(), FakeRenderizador()
    assert await _emitir(inspecao.id, storage, renderizador) == "V01"
    assert await _emitir(inspecao.id, storage, renderizador) == "V02"
    await _conferir_v01_v02(db_session, inspecao.id, storage)


class _RenderizadorSincronizado(FakeRenderizador):
    """Só libera o DOCX quando as duas emissões chegam nele: ambas disputam a versão juntas."""

    def __init__(self) -> None:
        super().__init__()
        self._barreira = threading.Barrier(2, timeout=10)

    def gerar_docx(self, contexto, fotos_bytes):
        self._barreira.wait()
        return super().gerar_docx(contexto, fotos_bytes)


class _StorageLento(FakeStorage):
    """Alarga a janela entre escolher a versão e o commit, onde a corrida apareceria."""

    def upload(self, key, file_bytes, content_type, *, max_size_bytes=None):
        time.sleep(0.2)
        return super().upload(key, file_bytes, content_type, max_size_bytes=max_size_bytes)


async def test_emissoes_concorrentes_nao_repetem_versao(db_session: AsyncSession, inspecao, monkeypatch):
    # A corrida só existe com duas vagas de emissão (o padrão é uma, T197).
    limite = LimiteEmissoes(2)
    monkeypatch.setattr(relatorio_service, "get_limite_emissoes", lambda: limite)
    storage, renderizador = _StorageLento(), _RenderizadorSincronizado()
    versoes = await asyncio.gather(
        _emitir(inspecao.id, storage, renderizador),
        _emitir(inspecao.id, storage, renderizador),
    )
    assert sorted(versoes) == ["V01", "V02"]
    await _conferir_v01_v02(db_session, inspecao.id, storage)
