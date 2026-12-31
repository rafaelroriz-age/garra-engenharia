"""Dependencies de FastAPI compartilhadas entre routers (BL-06).

`get_current_user` protege rotas autenticadas: extrai o token `Bearer` do
header `Authorization`, valida/decodifica via `app.core.security` e carrega o
`Usuario` correspondente. Retorna 401 em qualquer falha (token ausente,
inválido, expirado ou usuário inexistente/inativo).

GT183: o `Bearer` também pode ser um token de acesso pessoal (`garra_pat_...`). Nesse caso o
usuário é o dono do token (herda o perfil, e o RBAC de `require_role` segue igual); token
inválido, revogado ou expirado e dono inativo dão 401; escopo `leitura` só passa em GET/HEAD
(qualquer outro método dá 403); escopo `sugestao` acrescenta só
`POST /api/v1/sugestoes`; escopo `escrita` passa em qualquer método, exceto em `/api/v1/tokens*` (403:
token não gerencia tokens).
"""
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import DomainError, NotFoundError
from app.core.rate_limit import consumir_requisicao
from app.core.security import decode_access_token
from app.core.tokens_acesso import eh_token_pessoal, segredo_confere, separar_token
from app.models import Responsavel, TokenAcesso, Usuario
from app.services.storage import StorageClient, get_storage_client

# tokenUrl é apenas informativo para a documentação OpenAPI (login usa JSON, não form).
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

_CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Credenciais inválidas ou expiradas.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_storage_factory() -> Callable[[], StorageClient]:
    """Adia a criação do cliente de storage para quem talvez não precise dele.

    `Depends(get_storage_client)` abriria o bucket em toda requisição, e a rota falharia com 500
    com o storage indisponível: no cadastro sem assinatura nova e na leitura de fotos (T195).
    """
    return get_storage_client


# Com senha provisória, só estas rotas respondem.
_LIVRES_DA_TROCA = frozenset({"/api/v1/auth/me", "/api/v1/auth/trocar-senha"})


def _exigir_senha_definitiva(usuario: Usuario, caminho: str) -> None:
    if usuario.trocar_senha and caminho.rstrip("/") not in _LIVRES_DA_TROCA:
        raise DomainError(
            detail="Troque a senha provisória antes de continuar.",
            type_suffix="troca-de-senha-obrigatoria",
            title="Troca de senha obrigatória",
            status_code=status.HTTP_403_FORBIDDEN,
        )


# Métodos que o escopo `leitura` aceita (GT183).
_METODOS_LEITURA = frozenset({"GET", "HEAD"})
# Rotas de gestão de tokens (`app.api.v1.tokens`): fechadas a tokens de escrita.
_PREFIXO_TOKENS = "/api/v1/tokens"
# Única escrita do escopo `sugestao` (canal de sugestões do cliente pelo MCP).
_ROTA_SUGESTOES = "/api/v1/sugestoes"
# `ultimo_uso_em` é gravado no máximo uma vez por janela, para não escrever no banco a cada GET.
_JANELA_ULTIMO_USO = timedelta(minutes=1)


def _limitar_requisicoes(chave: str) -> None:
    """Aplica o limite de requisições autenticadas (GT184), ou lança 429 RFC 7807."""
    cfg = get_settings()
    espera = consumir_requisicao(
        chave, cfg.api_rate_limit_requisicoes, cfg.api_rate_limit_janela_segundos
    )
    if espera:
        raise DomainError(
            detail=f"Limite de requisições excedido. Tente novamente em {espera} segundos.",
            type_suffix="limite-requisicoes-excedido",
            title="Limite de requisições excedido",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            errors=[{"field": "retry_after_segundos", "message": str(espera)}],
            headers={"Retry-After": str(espera)},
        )


async def _usuario_por_token_pessoal(
    token: str, metodo: str, caminho: str, db: AsyncSession
) -> tuple[Usuario, TokenAcesso]:
    """Devolve o dono e o registro do token."""
    partes = separar_token(token)
    if partes is None:
        raise _CREDENTIALS_EXCEPTION
    prefixo, segredo = partes

    registro = await db.scalar(select(TokenAcesso).where(TokenAcesso.prefixo == prefixo))
    if registro is None or not segredo_confere(segredo, registro.hash):
        raise _CREDENTIALS_EXCEPTION
    agora = datetime.now(UTC)
    if registro.revogado_em is not None or (registro.expira_em is not None and registro.expira_em <= agora):
        raise _CREDENTIALS_EXCEPTION

    usuario = await db.get(Usuario, registro.usuario_id)
    if usuario is None or not usuario.ativo:
        raise _CREDENTIALS_EXCEPTION

    if registro.escopo == "leitura" and metodo.upper() not in _METODOS_LEITURA:
        raise DomainError(
            detail="Este token de acesso é só de leitura e não permite alterar dados.",
            type_suffix="escopo-insuficiente",
            title="Escopo insuficiente",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if registro.escopo == "sugestao" and metodo.upper() not in _METODOS_LEITURA:
        if metodo.upper() != "POST" or caminho.rstrip("/") != _ROTA_SUGESTOES:
            raise DomainError(
                detail="Este token de acesso só consulta dados e registra sugestões; não altera mais nada.",
                type_suffix="escopo-insuficiente",
                title="Escopo insuficiente",
                status_code=status.HTTP_403_FORBIDDEN,
            )

    if registro.escopo == "escrita" and caminho.startswith(_PREFIXO_TOKENS):
        # Token de escrita não gera nem revoga tokens: um token vazado não se multiplica.
        raise DomainError(
            detail="A gestão de tokens de acesso exige login; token de acesso não pode criar nem revogar tokens.",
            type_suffix="escopo-insuficiente",
            title="Escopo insuficiente",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if registro.ultimo_uso_em is None or agora - registro.ultimo_uso_em >= _JANELA_ULTIMO_USO:
        await db.execute(update(TokenAcesso).where(TokenAcesso.id == registro.id).values(ultimo_uso_em=agora))
        await db.commit()
    return usuario, registro


async def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    """Resolve o `Usuario` autenticado a partir do token `Bearer`, ou lança 401."""
    if token is None:
        raise _CREDENTIALS_EXCEPTION

    if eh_token_pessoal(token):
        usuario, registro = await _usuario_por_token_pessoal(
            token, request.method, request.url.path, db
        )
        _limitar_requisicoes(f"token:{registro.id}")
        request.state.token_acesso_nome = registro.nome
        _exigir_senha_definitiva(usuario, request.url.path)
        return usuario

    decodificado = decode_access_token(token)
    if decodificado is None:
        raise _CREDENTIALS_EXCEPTION
    subject, versao = decodificado

    try:
        usuario_id = uuid.UUID(subject)
    except ValueError:
        raise _CREDENTIALS_EXCEPTION from None

    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()
    if usuario is None or not usuario.ativo or usuario.versao_sessao != versao:
        raise _CREDENTIALS_EXCEPTION

    _limitar_requisicoes(f"usuario:{usuario.id}")
    _exigir_senha_definitiva(usuario, request.url.path)
    return usuario


async def get_optional_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> Usuario | None:
    """Como `get_current_user`, mas devolve `None` em vez de 401 quando não autenticado.

    Usado por rotas que mudam de comportamento conforme haja ou não sessão
    (ex.: bootstrap do primeiro usuário em `POST /auth/register`, BL-23). O 403 de escopo de
    um token pessoal (GT183) é `DomainError`, não `HTTPException`: não é engolido aqui.
    """
    try:
        return await get_current_user(request=request, token=token, db=db)
    except HTTPException:
        return None


def require_role(*roles: str):
    """Garante que o usuário autenticado possua um dos papéis exigidos."""

    async def dependency(current_user: Usuario = Depends(get_current_user)) -> Usuario:
        if current_user.role not in roles:
            raise DomainError(
                detail="Você não possui permissão para acessar este recurso.",
                type_suffix="acesso-negado",
                title="Acesso negado",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return current_user

    return dependency


# Perfis de acesso (RN-18, DEC-27/ADR-14). `require_equipe` cobre os dados de campo e as
# leituras internas; `require_auditor` cobre o que exige responsabilidade técnica ou
# administração (contratos, edificações, responsáveis, emissão de relatório e cadastro
# de usuários). O perfil `cliente` nunca alcança nenhuma das duas — só acessa `/portal/*`.
require_auditor = require_role("auditor")
require_equipe = require_role("auditor", "auxiliar")


async def get_limitador_legenda_ia():
    """Limitador de geração de legenda por IA (DEC-42 C), sobrescrevível em testes."""
    # Import tardio: `app.services.legenda_ia` importa este módulo no carregamento.
    from app.services.legenda_ia.limites import get_limitador_padrao

    return get_limitador_padrao()


async def limitar_geracao_legenda_ia(
    foto_id: uuid.UUID,
    usuario: Usuario = Depends(require_equipe),
    limitador=Depends(get_limitador_legenda_ia),
) -> None:
    """Consome a cota de geração do usuário e da foto, ou lança 429 RFC 7807.

    Roda antes de baixar a imagem e conta a tentativa, não o sucesso: o que falhar depois
    (foto inexistente, sem prompt ativo, erro do provedor) também gasta cota.
    """
    limitador.consumir(usuario.id, foto_id)


async def get_current_cliente_responsavel(
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Responsavel:
    """Resolve o `Responsavel` vinculado ao usuário autenticado para o Portal do Cliente."""
    result = await db.execute(select(Responsavel).where(Responsavel.usuario_id == current_user.id))
    responsavel = result.scalar_one_or_none()
    if responsavel is None:
        raise NotFoundError(
            detail="Nenhum responsável vinculado ao usuário autenticado foi encontrado.",
            type_suffix="recurso-nao-encontrado",
        )
    return responsavel
