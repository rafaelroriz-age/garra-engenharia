"""Sugestões do cliente sobre o desenvolvimento do sistema (tela Sugestões e MCP).

- `POST /api/v1/sugestoes` — qualquer usuário autenticado registra. É a única escrita que um token
  pessoal de escopo `sugestao` alcança (`app.api.deps`).
- `GET /api/v1/sugestoes` e `GET /{id}` — o auditor vê todas; os demais, só as próprias.
- `PUT /{id}` — só o auditor: muda o status e responde.
"""
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_auditor
from app.core.database import get_db
from app.core.errors import NotFoundError
from app.models import Sugestao, Usuario
from app.schemas.common import PaginatedResponse
from app.schemas.sugestao import (
    CategoriaSugestao,
    StatusSugestao,
    SugestaoCreate,
    SugestaoRead,
    SugestaoUpdate,
)
from app.services import auditoria_service

router = APIRouter(prefix="/api/v1/sugestoes", tags=["sugestoes"])


async def _obter(db: AsyncSession, sugestao_id: uuid.UUID, usuario: Usuario) -> Sugestao:
    sugestao = await db.get(Sugestao, sugestao_id)
    # Sugestão alheia responde 404, como no portal: não revela que ela existe.
    if sugestao is None or (usuario.role != "auditor" and sugestao.autor_id != usuario.id):
        raise NotFoundError("Sugestão não encontrada.")
    return sugestao


@router.post("", response_model=SugestaoRead, status_code=status.HTTP_201_CREATED)
async def criar_sugestao(
    dados: SugestaoCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
) -> Sugestao:
    token_nome = getattr(request.state, "token_acesso_nome", None)
    sugestao = Sugestao(
        **dados.model_dump(),
        autor_id=usuario.id,
        origem="mcp" if token_nome else "web",
        token_nome=token_nome,
    )
    db.add(sugestao)
    await db.commit()
    await db.refresh(sugestao)
    return sugestao


@router.get("", response_model=PaginatedResponse[SugestaoRead])
async def listar_sugestoes(
    status_: StatusSugestao | None = Query(None, alias="status"),
    categoria: CategoriaSugestao | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
) -> PaginatedResponse[SugestaoRead]:
    filtros = []
    if usuario.role != "auditor":
        filtros.append(Sugestao.autor_id == usuario.id)
    if status_:
        filtros.append(Sugestao.status == status_)
    if categoria:
        filtros.append(Sugestao.categoria == categoria)
    total = await db.scalar(select(func.count()).select_from(Sugestao).where(*filtros))
    linhas = await db.scalars(
        select(Sugestao)
        .where(*filtros)
        .order_by(Sugestao.criado_em.desc(), Sugestao.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return PaginatedResponse(
        items=[SugestaoRead.model_validate(s) for s in linhas], total=total or 0, page=page, page_size=page_size
    )


@router.get("/{sugestao_id}", response_model=SugestaoRead)
async def obter_sugestao(
    sugestao_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
) -> Sugestao:
    return await _obter(db, sugestao_id, usuario)


@router.put("/{sugestao_id}", response_model=SugestaoRead)
async def atualizar_sugestao(
    sugestao_id: uuid.UUID,
    dados: SugestaoUpdate,
    db: AsyncSession = Depends(get_db),
    auditor: Usuario = Depends(require_auditor),
) -> Sugestao:
    sugestao = await _obter(db, sugestao_id, auditor)
    antes = auditoria_service.snapshot(sugestao)
    enviados = dados.model_dump(exclude_unset=True)
    if enviados.get("status") is not None:
        sugestao.status = enviados["status"]
    if "resposta" in enviados:
        sugestao.resposta = enviados["resposta"]
    sugestao.atualizado_em = datetime.now(UTC)
    auditoria_service.registrar(db, acao="alterar", objeto=sugestao, antes=antes, usuario_id=auditor.id)
    await db.commit()
    await db.refresh(sugestao)
    return sugestao
