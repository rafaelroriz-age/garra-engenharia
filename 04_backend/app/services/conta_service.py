"""Regras de conta e senha (DEC-77): busca por e-mail, troca de senha e revogação de acessos."""
import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import rate_limit
from app.core.security import hash_password
from app.models import TokenAcesso, TokenSenha, Usuario


async def buscar_por_email(db: AsyncSession, email: str) -> Usuario | None:
    return await db.scalar(select(Usuario).where(func.lower(Usuario.email) == email.lower()))


def gerar_senha_provisoria() -> str:
    return secrets.token_urlsafe(9)


def hash_token_senha(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def revogar_tokens_pessoais(db: AsyncSession, usuario: Usuario) -> None:
    await db.execute(
        update(TokenAcesso)
        .where(TokenAcesso.usuario_id == usuario.id, TokenAcesso.revogado_em.is_(None))
        .values(revogado_em=datetime.now(UTC))
    )


async def invalidar_links(db: AsyncSession, usuario: Usuario) -> None:
    await db.execute(
        update(TokenSenha)
        .where(TokenSenha.usuario_id == usuario.id, TokenSenha.usado_em.is_(None))
        .values(usado_em=datetime.now(UTC))
    )


async def definir_senha(db: AsyncSession, usuario: Usuario, senha: str, *, provisoria: bool) -> None:
    """Grava a senha, derruba as sessões abertas e anula links pendentes. Não faz commit."""
    usuario.senha_hash = hash_password(senha)
    usuario.trocar_senha = provisoria
    usuario.versao_sessao += 1
    await invalidar_links(db, usuario)
    rate_limit.liberar_email(usuario.email)


async def criar_link_redefinicao(db: AsyncSession, usuario: Usuario, *, validade_minutos: int) -> str:
    """Devolve o token em claro (só vai no e-mail). Um pedido novo anula o anterior. Não faz commit."""
    await invalidar_links(db, usuario)
    token = secrets.token_urlsafe(32)
    db.add(
        TokenSenha(
            usuario_id=usuario.id,
            hash=hash_token_senha(token),
            expira_em=datetime.now(UTC) + timedelta(minutes=validade_minutos),
        )
    )
    return token


async def consumir_token_senha(db: AsyncSession, token: str) -> Usuario | None:
    """Marca o token como usado num único UPDATE (duas abas não usam o mesmo link). Não faz commit."""
    agora = datetime.now(UTC)
    usuario_id = await db.scalar(
        update(TokenSenha)
        .where(
            TokenSenha.hash == hash_token_senha(token),
            TokenSenha.usado_em.is_(None),
            TokenSenha.expira_em > agora,
        )
        .values(usado_em=agora)
        .returning(TokenSenha.usuario_id)
    )
    if usuario_id is None:
        return None
    usuario = await db.get(Usuario, usuario_id)
    return usuario if usuario is not None and usuario.ativo else None
