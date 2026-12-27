"""Schemas Pydantic v2 de autenticação (login, token JWT — BL-06, RNF-05)."""
from pydantic import BaseModel, EmailStr, Field

from app.schemas.usuario import SenhaNova


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TrocarSenhaRequest(BaseModel):
    senha_atual: str = Field(min_length=1)
    senha_nova: SenhaNova


class EsqueciSenhaRequest(BaseModel):
    email: EmailStr


class RedefinirSenhaRequest(BaseModel):
    token: str = Field(min_length=1, max_length=200)
    senha_nova: SenhaNova


class Mensagem(BaseModel):
    detail: str


class OpcoesAuth(BaseModel):
    recuperacao_por_email: bool
