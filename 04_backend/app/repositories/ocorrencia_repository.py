"""Repository de `Ocorrencia` (BL-14/BL-15, RF-04, RN-03, RN-04, RN-05, RN-10)."""
import uuid
from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Inspecao, Ocorrencia, SistemaPredial, Subsistema
from app.repositories.visita_repository import bloquear_inspecao
from app.schemas.ocorrencia import OcorrenciaCreate

_DETALHE_OPTIONS = (
    selectinload(Ocorrencia.fotos),
    selectinload(Ocorrencia.sistema),
    selectinload(Ocorrencia.subsistema),
)


async def get_by_id(db: AsyncSession, ocorrencia_id: uuid.UUID) -> Ocorrencia | None:
    result = await db.execute(select(Ocorrencia).options(*_DETALHE_OPTIONS).where(Ocorrencia.id == ocorrencia_id))
    return result.scalar_one_or_none()


async def _recarregar_com_detalhes(db: AsyncSession, ocorrencia_id: uuid.UUID) -> Ocorrencia:
    """Relê após o commit com as relações carregadas: `OcorrenciaRead.fotos` não pode usar lazy load."""
    result = await db.execute(
        select(Ocorrencia)
        .options(*_DETALHE_OPTIONS)
        .where(Ocorrencia.id == ocorrencia_id)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


async def inspecao_existe(db: AsyncSession, inspecao_id: uuid.UUID) -> bool:
    return await db.get(Inspecao, inspecao_id) is not None


async def get_sistema(db: AsyncSession, sistema_id: uuid.UUID) -> SistemaPredial | None:
    return await db.get(SistemaPredial, sistema_id)


async def get_subsistema(db: AsyncSession, subsistema_id: uuid.UUID) -> Subsistema | None:
    return await db.get(Subsistema, subsistema_id)


async def list_by_inspecao(
    db: AsyncSession,
    *,
    inspecao_id: uuid.UUID,
    sistema_id: uuid.UUID | None = None,
    grau_risco: str | None = None,
) -> list[Ocorrencia]:
    filtros = [Ocorrencia.inspecao_id == inspecao_id]
    if sistema_id:
        filtros.append(Ocorrencia.sistema_id == sistema_id)
    if grau_risco:
        filtros.append(Ocorrencia.grau_risco == grau_risco)

    result = await db.execute(
        select(Ocorrencia)
        .options(*_DETALHE_OPTIONS)
        .where(and_(*filtros))
        .order_by(Ocorrencia.seq_numero, Ocorrencia.id)
    )
    return list(result.scalars().all())


async def list_all_by_inspecao(db: AsyncSession, *, inspecao_id: uuid.UUID) -> list[Ocorrencia]:
    result = await db.execute(
        select(Ocorrencia)
        .options(*_DETALHE_OPTIONS)
        .where(Ocorrencia.inspecao_id == inspecao_id)
        .order_by(Ocorrencia.seq_numero, Ocorrencia.id)
    )
    return list(result.scalars().all())


async def create(
    db: AsyncSession,
    *,
    inspecao_id: uuid.UUID,
    dados: OcorrenciaCreate,
    criado_por_id: uuid.UUID | None = None,
    prioridade: int | None = None,
    prioridade_sugerida: int | None = None,
    prioridade_ajustada_por_id: uuid.UUID | None = None,
    prioridade_ajustada_em: datetime | None = None,
) -> Ocorrencia:
    # T199: mesma trava das visitas, para que duas criações simultâneas não leiam o mesmo max().
    await bloquear_inspecao(db, inspecao_id)
    ocorrencia = Ocorrencia(
        inspecao_id=inspecao_id,
        sistema_id=dados.sistema_id,
        subsistema_id=dados.subsistema_id,
        localizacao=dados.localizacao,
        situacao=dados.situacao,
        classificacao=dados.classificacao,
        tipo_anomalia=dados.tipo_anomalia,
        tipo_falha=dados.tipo_falha,
        grau_risco=dados.grau_risco,
        prioridade=prioridade,
        prioridade_sugerida=prioridade_sugerida,
        prioridade_ajustada_por_id=prioridade_ajustada_por_id,
        prioridade_ajustada_em=prioridade_ajustada_em,
        descricao=dados.descricao,
        gut_gravidade=dados.gut_gravidade,
        gut_urgencia=dados.gut_urgencia,
        gut_tendencia=dados.gut_tendencia,
        seq_numero=await _proximo_seq_numero(db, inspecao_id),
        criado_por_id=criado_por_id,
    )
    db.add(ocorrencia)
    await db.commit()
    return await _recarregar_com_detalhes(db, ocorrencia.id)


async def update(
    db: AsyncSession,
    ocorrencia: Ocorrencia,
    dados: OcorrenciaCreate,
    *,
    prioridade: int | None = None,
    prioridade_sugerida: int | None = None,
    prioridade_ajustada_por_id: uuid.UUID | None = None,
    prioridade_ajustada_em: datetime | None = None,
) -> Ocorrencia:
    # L6: a Inspeção e o `seq_numero` pertencem à ocorrência e não mudam via PUT.
    for campo, valor in dados.model_dump(exclude={"inspecao_id", "seq_numero"}).items():
        setattr(ocorrencia, campo, valor)
    # RN-04/DEC-29 (BL-15): a prioridade efetiva e o rastreio da sobrescrita são
    # calculados no service, nunca vêm crus do payload.
    ocorrencia.prioridade = prioridade
    ocorrencia.prioridade_sugerida = prioridade_sugerida
    ocorrencia.prioridade_ajustada_por_id = prioridade_ajustada_por_id
    ocorrencia.prioridade_ajustada_em = prioridade_ajustada_em
    await db.commit()
    return await _recarregar_com_detalhes(db, ocorrencia.id)


async def delete(db: AsyncSession, ocorrencia: Ocorrencia) -> None:
    await db.delete(ocorrencia)
    await db.commit()


async def _proximo_seq_numero(db: AsyncSession, inspecao_id: uuid.UUID) -> int:
    """Exige a inspeção bloqueada na transação. Não há UNIQUE: bancos antigos podem ter duplicatas."""
    maior_atual = (
        await db.execute(select(func.max(Ocorrencia.seq_numero)).where(Ocorrencia.inspecao_id == inspecao_id))
    ).scalar_one()
    return (maior_atual or 0) + 1
