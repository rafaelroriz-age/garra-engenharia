"""Gestão de usuários (DEC-77). Só `auditor`.

Listar, criar (com senha provisória), editar, desativar, reativar e gerar nova senha provisória.
Usuário não é apagado: desativar corta o acesso e preserva a autoria dos registros.
"""
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_auditor
from app.core.database import get_db
from app.core.errors import ConflictError, DomainError, NotFoundError
from app.core.security import hash_password
from app.models import Responsavel, Usuario
from app.schemas.usuario import (
    UsuarioAdminCreate,
    UsuarioAdminRead,
    UsuarioAdminUpdate,
    UsuarioProvisorio,
)
from app.services import auditoria_service, conta_service

router = APIRouter(prefix="/api/v1/usuarios", tags=["usuarios"])


def _montar(usuario: Usuario, vinculo: Responsavel | None) -> UsuarioAdminRead:
    return UsuarioAdminRead(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        role=usuario.role,
        ativo=usuario.ativo,
        trocar_senha=usuario.trocar_senha,
        responsavel_id=vinculo.id if vinculo else None,
        responsavel_nome=vinculo.nome if vinculo else None,
    )


async def _ler(db: AsyncSession, usuario: Usuario) -> UsuarioAdminRead:
    return _montar(usuario, await db.scalar(select(Responsavel).where(Responsavel.usuario_id == usuario.id)))


async def _buscar(db: AsyncSession, usuario_id: uuid.UUID) -> Usuario:
    usuario = await db.get(Usuario, usuario_id)
    if usuario is None:
        raise NotFoundError("Usuário não encontrado.")
    return usuario


@asynccontextmanager
async def _unicidade_em_409(db: AsyncSession) -> AsyncIterator[None]:
    """Corrida que passou pelas consultas prévias e esbarrou no UNIQUE: 409 em vez de 500."""
    try:
        yield
    except IntegrityError as exc:
        await db.rollback()
        if "uq_responsaveis_usuario_id" in str(exc.orig):
            raise ConflictError("Este usuário já está vinculado a outro responsável.") from exc
        if "usuarios_email" in str(exc.orig):  # ix_usuarios_email e uq_usuarios_email_lower
            raise ConflictError("Email já cadastrado.") from exc
        raise


def _recusar_a_propria(usuario: Usuario, auditor: Usuario, o_que: str) -> None:
    if usuario.id == auditor.id:
        raise DomainError(f"Você não pode {o_que} a própria conta.", type_suffix="propria-conta")


async def _exigir_outro_auditor(db: AsyncSession, usuario: Usuario) -> None:
    """O sistema não pode ficar sem auditor ativo. Trava as linhas contra duas remoções simultâneas."""
    ativos = (
        await db.scalars(
            select(Usuario.id).where(Usuario.role == "auditor", Usuario.ativo.is_(True)).with_for_update()
        )
    ).all()
    if usuario.role == "auditor" and usuario.ativo and len(ativos) <= 1:
        raise DomainError("É preciso manter ao menos um auditor ativo.", type_suffix="ultimo-auditor")


async def _vincular(db: AsyncSession, usuario: Usuario, responsavel_id: uuid.UUID | None) -> None:
    atual = await db.scalar(select(Responsavel).where(Responsavel.usuario_id == usuario.id))
    if atual is not None and atual.id == responsavel_id:
        return
    novo = None
    if responsavel_id is not None:
        if usuario.role != "cliente":
            raise DomainError("Só o perfil cliente é vinculado a um responsável.", type_suffix="vinculo-invalido")
        # Trava e relê: sem isso, dois vínculos simultâneos ao mesmo responsável passariam na
        # checagem abaixo e o último sobrescreveria o primeiro sem erro.
        novo = await db.get(Responsavel, responsavel_id, with_for_update=True, populate_existing=True)
        if novo is None:
            raise DomainError("Responsável não encontrado.", type_suffix="vinculo-invalido")
        if novo.usuario_id is not None:
            raise ConflictError("Este responsável já está vinculado a outro usuário.")
    if atual is not None:
        atual.usuario_id = None
        await db.flush()  # libera a unicidade antes de gravar o novo vínculo
    if novo is not None:
        novo.usuario_id = usuario.id


@router.get("", response_model=list[UsuarioAdminRead])
async def listar(
    db: AsyncSession = Depends(get_db),
    _auditor: Usuario = Depends(require_auditor),
) -> list[UsuarioAdminRead]:
    linhas = await db.execute(
        select(Usuario, Responsavel)
        .outerjoin(Responsavel, Responsavel.usuario_id == Usuario.id)
        .order_by(Usuario.ativo.desc(), func.lower(Usuario.nome), Usuario.id)
    )
    return [_montar(usuario, vinculo) for usuario, vinculo in linhas.all()]


@router.post("", response_model=UsuarioProvisorio, status_code=status.HTTP_201_CREATED)
async def criar(
    dados: UsuarioAdminCreate,
    db: AsyncSession = Depends(get_db),
    auditor: Usuario = Depends(require_auditor),
) -> UsuarioProvisorio:
    if await conta_service.buscar_por_email(db, dados.email) is not None:
        raise ConflictError("Email já cadastrado.")
    senha = conta_service.gerar_senha_provisoria()
    usuario = Usuario(
        nome=dados.nome,
        email=dados.email.lower(),
        senha_hash=hash_password(senha),
        role=dados.role,
        ativo=True,
        trocar_senha=True,
    )
    async with _unicidade_em_409(db):
        db.add(usuario)
        await db.flush()
        await _vincular(db, usuario, dados.responsavel_id)
        auditoria_service.registrar(db, acao="criar", objeto=usuario, usuario_id=auditor.id)
        await db.commit()
    await db.refresh(usuario)
    return UsuarioProvisorio(**(await _ler(db, usuario)).model_dump(), senha_provisoria=senha)


@router.put("/{usuario_id}", response_model=UsuarioAdminRead)
async def atualizar(
    usuario_id: uuid.UUID,
    dados: UsuarioAdminUpdate,
    db: AsyncSession = Depends(get_db),
    auditor: Usuario = Depends(require_auditor),
) -> UsuarioAdminRead:
    usuario = await _buscar(db, usuario_id)
    antes = auditoria_service.snapshot(usuario)
    if dados.role is not None and dados.role != usuario.role:
        _recusar_a_propria(usuario, auditor, "mudar o perfil de")
        await _exigir_outro_auditor(db, usuario)
        if usuario.role == "cliente":
            await _vincular(db, usuario, None)
        usuario.role = dados.role
    if dados.nome is not None:
        usuario.nome = dados.nome
    if dados.email is not None and dados.email.lower() != usuario.email.lower():
        if await conta_service.buscar_por_email(db, dados.email) is not None:
            raise ConflictError("Email já cadastrado.")
        async with _unicidade_em_409(db):
            usuario.email = dados.email.lower()
            await conta_service.invalidar_links(db, usuario)  # o link foi para o endereço antigo
    async with _unicidade_em_409(db):
        if "responsavel_id" in dados.model_fields_set:
            await _vincular(db, usuario, dados.responsavel_id)
        auditoria_service.registrar(db, acao="alterar", objeto=usuario, antes=antes, usuario_id=auditor.id)
        await db.commit()
    await db.refresh(usuario)
    return await _ler(db, usuario)


@router.post("/{usuario_id}/desativar", response_model=UsuarioAdminRead)
async def desativar(
    usuario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auditor: Usuario = Depends(require_auditor),
) -> UsuarioAdminRead:
    """Corta o acesso na hora: sessões, links pendentes e tokens de acesso pessoais."""
    usuario = await _buscar(db, usuario_id)
    _recusar_a_propria(usuario, auditor, "desativar")
    await _exigir_outro_auditor(db, usuario)
    antes = auditoria_service.snapshot(usuario)
    usuario.ativo = False
    usuario.versao_sessao += 1
    await conta_service.invalidar_links(db, usuario)
    await conta_service.revogar_tokens_pessoais(db, usuario)
    auditoria_service.registrar(db, acao="alterar", objeto=usuario, antes=antes, usuario_id=auditor.id)
    await db.commit()
    await db.refresh(usuario)
    return await _ler(db, usuario)


@router.post("/{usuario_id}/reativar", response_model=UsuarioAdminRead)
async def reativar(
    usuario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auditor: Usuario = Depends(require_auditor),
) -> UsuarioAdminRead:
    usuario = await _buscar(db, usuario_id)
    antes = auditoria_service.snapshot(usuario)
    usuario.ativo = True
    auditoria_service.registrar(db, acao="alterar", objeto=usuario, antes=antes, usuario_id=auditor.id)
    await db.commit()
    await db.refresh(usuario)
    return await _ler(db, usuario)


@router.post("/{usuario_id}/senha-provisoria", response_model=UsuarioProvisorio)
async def senha_provisoria(
    usuario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auditor: Usuario = Depends(require_auditor),
) -> UsuarioProvisorio:
    """Para quem esqueceu a senha: gera outra, obriga a troca e revoga sessões e tokens."""
    usuario = await _buscar(db, usuario_id)
    _recusar_a_propria(usuario, auditor, "gerar senha provisória para")
    antes = auditoria_service.snapshot(usuario)
    senha = conta_service.gerar_senha_provisoria()
    await conta_service.definir_senha(db, usuario, senha, provisoria=True)
    await conta_service.revogar_tokens_pessoais(db, usuario)
    auditoria_service.registrar(db, acao="alterar", objeto=usuario, antes=antes, usuario_id=auditor.id)
    await db.commit()
    await db.refresh(usuario)
    return UsuarioProvisorio(**(await _ler(db, usuario)).model_dump(), senha_provisoria=senha)
