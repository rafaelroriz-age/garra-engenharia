"""Service Layer de `Contrato` (BL-09, RF-02, RF-12, RN-06, RN-09).

Valida a existência das entidades referenciadas (Edificação, fiscal e
responsáveis das executoras) antes de delegar a criação/atualização em
cascata ao repository.
"""
import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, DomainError, NotFoundError
from app.models import Contrato, Edificacao, Responsavel
from app.models.tipo_servico import TipoServico
from app.repositories import contrato_repository, inspecao_repository, visita_repository
from app.schemas.contrato import ContratoCreatePayload, ContratoUpdatePayload
from app.services import auditoria_service


async def _validar_referencias(db: AsyncSession, dados: ContratoCreatePayload | ContratoUpdatePayload) -> None:
    edificacao = await db.get(Edificacao, dados.edificacao_id)
    if edificacao is None:
        raise NotFoundError(
            f"Edificação '{dados.edificacao_id}' não encontrada.",
            type_suffix="edificacao-nao-encontrada",
        )

    # GT175: contratante inexistente passava pela validação e só esbarrava na FK; agora é 404 como o fiscal.
    if dados.contratante_id is not None and await db.get(Responsavel, dados.contratante_id) is None:
        raise NotFoundError(
            f"Contratante '{dados.contratante_id}' não encontrado.",
            type_suffix="contratante-nao-encontrado",
        )

    ids_responsaveis = {dados.fiscal_id}
    for executor in dados.executores:
        ids_responsaveis.add(executor.responsavel_legal_id)
        if executor.rte_id is not None:
            ids_responsaveis.add(executor.rte_id)

    result = await db.execute(select(Responsavel.id).where(Responsavel.id.in_(ids_responsaveis)))
    encontrados = set(result.scalars().all())
    faltantes = ids_responsaveis - encontrados
    if faltantes:
        raise NotFoundError(
            f"Responsável(is) não encontrado(s): {', '.join(str(i) for i in faltantes)}.",
            type_suffix="responsavel-nao-encontrado",
        )


async def listar(
    db: AsyncSession,
    *,
    page: int,
    page_size: int,
    tipo_servico: str | None = None,
    status_contrato: str | None = None,
    edificacao_id: uuid.UUID | None = None,
    data_de: date | None = None,
    data_ate: date | None = None,
) -> tuple[list[Contrato], int]:
    if data_de is not None and data_ate is not None and data_de > data_ate:
        raise DomainError(
            "A data inicial do período não pode ser posterior à data final.",
            type_suffix="periodo-invalido",
            title="Período inválido",
        )
    return await contrato_repository.list_paginated(
        db,
        page=page,
        page_size=page_size,
        tipo_servico=tipo_servico,
        status_contrato=status_contrato,
        edificacao_id=edificacao_id,
        data_de=data_de,
        data_ate=data_ate,
    )


async def obter_por_id(db: AsyncSession, contrato_id: uuid.UUID) -> Contrato:
    contrato = await contrato_repository.get_by_id(db, contrato_id)
    if contrato is None:
        raise NotFoundError(f"Contrato '{contrato_id}' não encontrado.", type_suffix="contrato-nao-encontrado")
    return contrato


async def criar(
    db: AsyncSession, dados: ContratoCreatePayload, *, usuario_id: uuid.UUID | None = None
) -> Contrato:
    if not dados.art_fiscalizacao.strip():
        raise DomainError(
            "ART de Fiscalização é obrigatória (RN-09).",
            type_suffix="art-fiscalizacao-obrigatoria",
            title="Contrato inválido",
        )
    await _validar_referencias(db, dados)
    # GT181: só as colunas do contrato; executoras e NBRs (tabelas filhas) ficam fora do diff.
    auditoria_service.registrar(db, acao="criar", classe=Contrato, usuario_id=usuario_id)
    return await contrato_repository.create_with_executores_nbrs(db, dados)


async def _recusar_troca_de_tipo_com_registros(db: AsyncSession, contrato: Contrato, novo_tipo: str) -> None:
    """RF-02 (T199): o tipo define o que se registra em campo e o laudo emitido; com trabalho feito, não muda.

    Tipo antigo fora do enum (texto livre anterior a V1-01) pode ser corrigido: sem isso, o
    contrato não aceitaria mais nenhuma edição, porque o payload só aceita os tipos do enum.
    """
    inspecao = contrato.inspecao
    if inspecao is None:
        return
    atual = TipoServico.normalizar(inspecao.tipo) or TipoServico.normalizar(contrato.tipo_servico)
    if atual is None or atual is TipoServico.normalizar(novo_tipo):
        return
    # A trava impede que uma visita ou ocorrência seja criada entre a checagem e o commit.
    await visita_repository.bloquear_inspecao(db, inspecao.id)
    registros = await inspecao_repository.registros_existentes(db, inspecao.id)
    if registros:
        raise ConflictError(
            f"O tipo de serviço não pode mudar de {atual} para {novo_tipo}: a inspeção já tem "
            f"{', '.join(registros)}.",
            type_suffix="contrato-tipo-com-registros",
        )


async def atualizar(
    db: AsyncSession,
    contrato_id: uuid.UUID,
    dados: ContratoUpdatePayload,
    *,
    usuario_id: uuid.UUID | None = None,
) -> Contrato:
    if not dados.art_fiscalizacao.strip():
        raise DomainError(
            "ART de Fiscalização é obrigatória (RN-09).",
            type_suffix="art-fiscalizacao-obrigatoria",
            title="Contrato inválido",
        )
    contrato = await obter_por_id(db, contrato_id)
    await _validar_referencias(db, dados)
    await _recusar_troca_de_tipo_com_registros(db, contrato, dados.tipo_servico)
    auditoria_service.registrar(
        db, acao="alterar", objeto=contrato, antes=auditoria_service.snapshot(contrato), usuario_id=usuario_id
    )
    return await contrato_repository.update_with_executores_nbrs(db, contrato, dados)
