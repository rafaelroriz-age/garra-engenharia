"""Tokens de acesso pessoais (GT183): criar, listar e revogar. Só `auditor`.

`POST /api/v1/tokens` cria um token para qualquer usuário e devolve o valor completo uma única
vez; `GET /api/v1/tokens` lista sem segredo; `POST /api/v1/tokens/{id}/revogar` revoga (a partir
daí o token recebe 401). Quem usa o token herda o perfil do dono (`app.api.deps.get_current_user`).
"""
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_auditor
from app.core.database import get_db
from app.core.errors import ConflictError, DomainError, NotFoundError
from app.core.tokens_acesso import gerar_prefixo, gerar_segredo, hash_segredo, montar_token
from app.models import TokenAcesso, Usuario
from app.schemas.token_acesso import TokenAcessoCreate, TokenAcessoCriado, TokenAcessoRead

router = APIRouter(prefix="/api/v1/tokens", tags=["tokens"])

_TENTATIVAS_PREFIXO = 5


async def _prefixo_livre(db: AsyncSession) -> str:
    for _ in range(_TENTATIVAS_PREFIXO):
        prefixo = gerar_prefixo()
        existe = await db.scalar(select(TokenAcesso.id).where(TokenAcesso.prefixo == prefixo))
        if existe is None:
            return prefixo
    raise ConflictError("Não foi possível gerar um prefixo único para o token; tente de novo.")


@router.post("", response_model=TokenAcessoCriado, status_code=status.HTTP_201_CREATED)
async def criar_token(
    dados: TokenAcessoCreate,
    db: AsyncSession = Depends(get_db),
    _auditor: Usuario = Depends(require_auditor),
) -> TokenAcessoCriado:
    dono = await db.get(Usuario, dados.usuario_id)
    if dono is None:
        raise NotFoundError("Usuário não encontrado.")
    if not dono.ativo:
        raise DomainError("Não é possível criar token para usuário inativo.", type_suffix="usuario-inativo")
    if dados.expira_em is not None and dados.expira_em <= datetime.now(UTC):
        raise DomainError("A data de expiração precisa estar no futuro.", type_suffix="expiracao-invalida")

    prefixo = await _prefixo_livre(db)
    segredo = gerar_segredo()
    token = TokenAcesso(
        usuario_id=dono.id,
        nome=dados.nome,
        prefixo=prefixo,
        hash=hash_segredo(segredo),
        escopo=dados.escopo,
        expira_em=dados.expira_em,
    )
    db.add(token)
    await db.commit()
    await db.refresh(token)
    lido = TokenAcessoRead.model_validate(token)
    return TokenAcessoCriado(**lido.model_dump(), token=montar_token(prefixo, segredo))


@router.get("", response_model=list[TokenAcessoRead])
async def listar_tokens(
    usuario_id: uuid.UUID | None = Query(default=None, description="Filtra pelos tokens de um usuário."),
    db: AsyncSession = Depends(get_db),
    _auditor: Usuario = Depends(require_auditor),
) -> list[TokenAcesso]:
    consulta = select(TokenAcesso).order_by(TokenAcesso.criado_em.desc(), TokenAcesso.id.desc())
    if usuario_id is not None:
        consulta = consulta.where(TokenAcesso.usuario_id == usuario_id)
    return list((await db.scalars(consulta)).all())


@router.post("/{token_id}/revogar", response_model=TokenAcessoRead)
async def revogar_token(
    token_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _auditor: Usuario = Depends(require_auditor),
) -> TokenAcesso:
    """Revoga o token. Repetir a chamada não muda a data da primeira revogação."""
    token = await db.get(TokenAcesso, token_id)
    if token is None:
        raise NotFoundError("Token não encontrado.")
    if token.revogado_em is None:
        token.revogado_em = datetime.now(UTC)
        await db.commit()
        await db.refresh(token)
    return token
