"""Schemas Pydantic v2 de `Usuario` (autenticação, BL-06)."""
import uuid
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

Perfil = Literal["auditor", "auxiliar", "cliente"]


def _limite_do_bcrypt(senha: str) -> str:
    """O bcrypt ignora o que passa de 72 bytes: recusar é melhor que truncar em silêncio."""
    if len(senha.encode("utf-8")) > 72:
        raise ValueError("A senha pode ter no máximo 72 bytes.")
    return senha


SenhaNova = Annotated[str, Field(min_length=8), AfterValidator(_limite_do_bcrypt)]


class UsuarioBase(BaseModel):
    nome: str = Field(min_length=1)
    email: EmailStr


class UsuarioCreate(UsuarioBase):
    senha: str = Field(min_length=8, description="Senha em texto plano — nunca armazenada nem retornada.")
    # Onboarding dos usuários Cliente (DEC-18) e Auxiliar (DEC-27) é manual, feito por um auditor.
    role: Literal["auditor", "auxiliar", "cliente"] = "auditor"


class UsuarioRead(UsuarioBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ativo: bool
    role: str
    trocar_senha: bool = False


class UsuarioAdminRead(UsuarioRead):
    """Linha da tela de usuários; `responsavel_*` é o vínculo do portal do cliente."""

    # Contas antigas podem ter e-mail que o validador atual recusaria; listar não pode falhar.
    email: str
    responsavel_id: uuid.UUID | None = None
    responsavel_nome: str | None = None


class UsuarioProvisorio(UsuarioAdminRead):
    senha_provisoria: str = Field(description="Mostrada uma única vez.")


class UsuarioAdminCreate(UsuarioBase):
    role: Perfil
    responsavel_id: uuid.UUID | None = None


class UsuarioAdminUpdate(BaseModel):
    """Só o que veio no corpo muda; `responsavel_id: null` desfaz o vínculo."""

    nome: str | None = Field(default=None, min_length=1)
    email: EmailStr | None = None
    role: Perfil | None = None
    responsavel_id: uuid.UUID | None = None
