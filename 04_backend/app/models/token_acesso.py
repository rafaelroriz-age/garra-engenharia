"""Modelo `TokenAcesso` — token de acesso pessoal com escopo, revogável (GT183).

Pedido do cliente em `00_docs/cliente_sugestoes/Especificacao_Integracao_Claude.md` §2.3 e §8
(análise I-04/I-20). O token tem o formato `garra_pat_<prefixo>_<segredo>`; a tabela guarda só o
`prefixo` (8 caracteres, visível na listagem e usado na busca) e o SHA-256 do segredo. O segredo
nunca é persistido: é mostrado uma única vez, na criação.

`escopo` é um conjunto fechado (`ESCOPOS_TOKEN`): `leitura` (só GET/HEAD), `sugestao` (leitura + registrar
sugestão) e `escrita` (qualquer método, menos a gestão de tokens; ver `app.api.deps`). Um escopo novo entra com migration que troca o
`CheckConstraint`.
"""
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

ESCOPOS_TOKEN = ("leitura", "sugestao", "escrita")


class TokenAcesso(Base):
    __tablename__ = "tokens_acesso"
    __table_args__ = (
        CheckConstraint("escopo IN ('leitura', 'sugestao', 'escrita')", name="ck_tokens_acesso_escopo"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    prefixo: Mapped[str] = mapped_column(String(8), nullable=False, unique=True)
    hash: Mapped[str] = mapped_column(String(64), nullable=False)
    escopo: Mapped[str] = mapped_column(String(30), nullable=False, default="leitura")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expira_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revogado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ultimo_uso_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
