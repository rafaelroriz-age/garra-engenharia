"""Endpoints de autenticação (BL-06, RNF-05, DEC-05; hardening em BL-23).

- `POST /api/v1/auth/register` — cria novo usuário. Exige um `auditor`
  autenticado, exceto quando ainda não existe nenhum usuário (bootstrap da
  primeira instalação) — OWASP A01/A07.
- `POST /api/v1/auth/login` — valida email/senha e retorna access token JWT,
  com limite de tentativas malsucedidas por (IP, e-mail) — OWASP A07.
- `GET /api/v1/auth/me` — retorna os dados do usuário autenticado.
- `POST /api/v1/auth/trocar-senha` — troca voluntária ou da senha provisória (DEC-77).
- `POST /api/v1/auth/esqueci-senha` e `/redefinir-senha` — recuperação por link de uso único.
- `GET /api/v1/auth/opcoes` — diz à tela de login se há envio de e-mail.

Ver `app/api/deps.py` (`get_current_user`) para proteção de rotas e
`app/core/security.py` para hashing/JWT.
"""
from functools import lru_cache

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_optional_user
from app.core import rate_limit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import DomainError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import Usuario
from app.schemas import (
    EsqueciSenhaRequest,
    LoginRequest,
    Mensagem,
    OpcoesAuth,
    RedefinirSenhaRequest,
    Token,
    TrocarSenhaRequest,
    UsuarioCreate,
    UsuarioRead,
)
from app.services import auditoria_service, conta_service
from app.services.email import EnviadorEmail, get_enviador_email

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _sessao(usuario: Usuario) -> Token:
    return Token(access_token=create_access_token(subject=str(usuario.id), versao=usuario.versao_sessao))


@lru_cache(maxsize=1)
def _hash_inexistente() -> str:
    return hash_password("conta-inexistente")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "desconhecido"


@router.post("/register", response_model=UsuarioRead, status_code=status.HTTP_201_CREATED)
async def register(
    dados: UsuarioCreate,
    db: AsyncSession = Depends(get_db),
    usuario_atual: Usuario | None = Depends(get_optional_user),
) -> Usuario:
    """Cria um novo usuário (uso interno da equipe, sem cadastro público)."""
    total_usuarios = await db.scalar(select(func.count()).select_from(Usuario))
    if total_usuarios and (usuario_atual is None or usuario_atual.role != "auditor"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas um auditor autenticado pode cadastrar novos usuários.",
        )

    if await conta_service.buscar_por_email(db, dados.email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email já cadastrado.")

    usuario = Usuario(
        nome=dados.nome,
        email=dados.email.lower(),
        senha_hash=hash_password(dados.senha),
        ativo=True,
        role=dados.role or "auditor",
    )
    db.add(usuario)
    try:
        await db.commit()
    except IntegrityError as exc:  # mesmo e-mail cadastrado entre a consulta e o commit
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email já cadastrado.") from exc
    await db.refresh(usuario)
    return usuario


@router.post("/login", response_model=Token)
async def login(dados: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)) -> Token:
    """Valida email/senha e retorna um access token JWT."""
    ip = _client_ip(request)

    bloqueio_restante = rate_limit.segundos_ate_liberar(ip, dados.email)
    if bloqueio_restante:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login. Tente novamente mais tarde.",
            headers={"Retry-After": str(bloqueio_restante)},
        )

    usuario = await conta_service.buscar_por_email(db, dados.email)

    # Mesmo custo de bcrypt com ou sem conta: o tempo de resposta não revela se o e-mail existe.
    senha_ok = verify_password(dados.senha, usuario.senha_hash if usuario else _hash_inexistente())
    if usuario is None or not usuario.ativo or not senha_ok:
        rate_limit.registrar_falha(ip, dados.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha inválidos.",
        )

    rate_limit.registrar_sucesso(ip, dados.email)
    return _sessao(usuario)


@router.get("/me", response_model=UsuarioRead)
async def me(usuario_atual: Usuario = Depends(get_current_user)) -> Usuario:
    """Retorna os dados do usuário autenticado (identificado pelo token)."""
    return usuario_atual


@router.post("/trocar-senha", response_model=Token)
async def trocar_senha(
    dados: TrocarSenhaRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
) -> Token:
    """Troca a própria senha e devolve um token novo; as outras sessões caem."""
    ip, chave = _client_ip(request), f"troca:{usuario.email}"
    espera = rate_limit.segundos_ate_liberar(ip, chave)
    if espera:
        raise DomainError(
            "Muitas tentativas. Tente novamente mais tarde.",
            type_suffix="muitas-tentativas",
            title="Muitas tentativas",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(espera)},
        )
    # 422, e não 401: o front trata 401 como sessão expirada.
    if not verify_password(dados.senha_atual, usuario.senha_hash):
        rate_limit.registrar_falha(ip, chave)
        raise DomainError("A senha atual não confere.", type_suffix="senha-atual-incorreta")
    if dados.senha_nova == dados.senha_atual:
        raise DomainError("A senha nova precisa ser diferente da atual.", type_suffix="senha-repetida")
    rate_limit.registrar_sucesso(ip, chave)

    antes = auditoria_service.snapshot(usuario)
    await conta_service.definir_senha(db, usuario, dados.senha_nova, provisoria=False)
    auditoria_service.registrar(db, acao="alterar", objeto=usuario, antes=antes, usuario_id=usuario.id)
    await db.commit()
    await db.refresh(usuario)
    return _sessao(usuario)


@router.get("/opcoes", response_model=OpcoesAuth)
async def opcoes(enviador: EnviadorEmail = Depends(get_enviador_email)) -> OpcoesAuth:
    return OpcoesAuth(recuperacao_por_email=enviador.ativo)


@router.post("/esqueci-senha", response_model=Mensagem, status_code=status.HTTP_202_ACCEPTED)
async def esqueci_senha(
    dados: EsqueciSenhaRequest,
    request: Request,
    tarefas: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    enviador: EnviadorEmail = Depends(get_enviador_email),
) -> Mensagem:
    """Envia o link de redefinição. A resposta não revela se o e-mail tem conta."""
    ip, chave = _client_ip(request), f"recuperacao:{dados.email}"
    espera = rate_limit.segundos_ate_liberar(ip, chave)
    if espera:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitos pedidos de recuperação. Tente novamente mais tarde.",
            headers={"Retry-After": str(espera)},
        )
    rate_limit.registrar_falha(ip, chave)

    usuario = await conta_service.buscar_por_email(db, dados.email) if enviador.ativo else None
    if usuario is not None and usuario.ativo:
        settings = get_settings()
        token = await conta_service.criar_link_redefinicao(
            db, usuario, validade_minutos=settings.senha_token_validade_minutos
        )
        await db.commit()
        # Token no fragmento (#): não é enviado ao servidor do front nem aparece em log de acesso.
        link = f"{settings.frontend_base_url.rstrip('/')}/redefinir-senha/#token={token}"
        # Em tarefa de fundo para o tempo de resposta não denunciar quem tem conta.
        tarefas.add_task(
            enviador.enviar,
            para=usuario.email,
            assunto="Garra Perícias: redefinição de senha",
            texto=(
                f"Olá, {usuario.nome}.\n\n"
                "Recebemos um pedido para redefinir a sua senha. Abra o link abaixo para escolher uma nova:\n\n"
                f"{link}\n\n"
                f"O link vale por {settings.senha_token_validade_minutos} minutos e só funciona uma vez.\n"
                "Se não foi você, ignore este e-mail: a senha atual continua valendo.\n"
            ),
        )
    return Mensagem(detail="Se houver uma conta com este e-mail, o link de redefinição foi enviado.")


@router.post("/redefinir-senha", response_model=Mensagem)
async def redefinir_senha(dados: RedefinirSenhaRequest, db: AsyncSession = Depends(get_db)) -> Mensagem:
    """Define a senha nova a partir do link; derruba sessões e revoga tokens de acesso pessoais."""
    usuario = await conta_service.consumir_token_senha(db, dados.token)
    if usuario is None:
        raise DomainError("Link inválido ou expirado. Peça um novo.", type_suffix="link-invalido")
    antes = auditoria_service.snapshot(usuario)
    await conta_service.definir_senha(db, usuario, dados.senha_nova, provisoria=False)
    await conta_service.revogar_tokens_pessoais(db, usuario)
    auditoria_service.registrar(db, acao="alterar", objeto=usuario, antes=antes, usuario_id=usuario.id)
    await db.commit()
    return Mensagem(detail="Senha redefinida. Entre com a senha nova.")
