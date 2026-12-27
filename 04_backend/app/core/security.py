"""Hashing de senha (bcrypt) e emissão/validação de token JWT (BL-06, RNF-05).

Ver DEC-05 (`00_docs/projeto/decisoes.md`) e `app/core/config.py` para as
variáveis `JWT_SECRET_KEY`/`JWT_ALGORITHM`/`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`.
"""
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Nome da claim usada para identificar o usuário no payload do token (subject = id do usuário).
SUBJECT_CLAIM = "sub"
# Versão da sessão do usuário (`Usuario.versao_sessao`): revoga JWTs ao trocar a senha.
VERSION_CLAIM = "ver"


def hash_password(senha: str) -> str:
    """Gera o hash bcrypt de uma senha em texto plano."""
    return _pwd_context.hash(senha)


def verify_password(senha: str, senha_hash: str) -> bool:
    """Verifica se a senha em texto plano corresponde ao hash armazenado."""
    return _pwd_context.verify(senha, senha_hash)


def create_access_token(subject: str, expires_delta: timedelta | None = None, *, versao: int = 0) -> str:
    """Cria um token JWT assinado, com `subject` (id do usuário) como claim `sub`."""
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes)
    )
    payload: dict[str, Any] = {SUBJECT_CLAIM: subject, VERSION_CLAIM: versao, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> tuple[str, int] | None:
    """`(subject, versao)` do token, ou `None` se inválido/expirado.

    Token sem a claim de versão (emitido antes da DEC-77) vale como versão 0.
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None
    subject = payload.get(SUBJECT_CLAIM)
    return None if subject is None else (subject, payload.get(VERSION_CLAIM, 0))
