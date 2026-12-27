"""Modelo `Usuario` — conta de login do sistema (autenticação, BL-06/RNF-05).

Entidade nova, fora do diagrama ER original (`00_docs/arquitetura.md` Seção 3):
representa quem acessa o sistema (uso individual ou pequena equipe), distinta
de `Responsavel` (fiscal/RTE/responsável legal — apenas dado de referência do
contrato, sem credenciais). Ver DEC-15 (`00_docs/projeto/decisoes.md`).
"""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.responsavel import Responsavel


class Usuario(Base):
    """Conta de login (email + hash de senha) usada para autenticação JWT."""

    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    role: Mapped[str] = mapped_column(String, nullable=False, default="auditor", server_default="auditor")

    # Muda a cada troca de senha ou desativação: JWT emitido com versão anterior deixa de valer.
    versao_sessao: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # Senha provisória (gerada pelo auditor): só `/auth/me` e `/auth/trocar-senha` respondem.
    trocar_senha: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    responsavel: Mapped["Responsavel | None"] = relationship(back_populates="usuario", uselist=False)


# E-mail é o login: "Joao@" e "joao@" são a mesma conta.
Index("uq_usuarios_email_lower", func.lower(Usuario.email), unique=True)
