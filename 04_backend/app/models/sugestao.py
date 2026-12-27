"""Modelo `Sugestao` — canal de sugestões do cliente sobre o desenvolvimento do sistema.

Entra pela tela Sugestões ou pelo MCP (`registrar_sugestao`), para o cliente pedir ajustes direto
do assistente de IA dele. `origem` diz por onde veio e `token_nome` guarda o rótulo do token usado
(ex.: "Claude do Roniel"), já que o token pessoal grava com o usuário do dono.
"""
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.usuario import Usuario

CATEGORIAS_SUGESTAO = ("funcionalidade", "ajuste", "erro", "duvida", "outro")
STATUS_SUGESTAO = ("nova", "em_analise", "planejada", "em_desenvolvimento", "concluida", "recusada")
ORIGENS_SUGESTAO = ("web", "mcp")


def _lista_sql(valores: tuple[str, ...]) -> str:
    return ", ".join(f"'{valor}'" for valor in valores)


class Sugestao(Base):
    __tablename__ = "sugestoes"
    __table_args__ = (
        CheckConstraint(f"categoria IN ({_lista_sql(CATEGORIAS_SUGESTAO)})", name="ck_sugestoes_categoria"),
        CheckConstraint(f"status IN ({_lista_sql(STATUS_SUGESTAO)})", name="ck_sugestoes_status"),
        CheckConstraint(f"origem IN ({_lista_sql(ORIGENS_SUGESTAO)})", name="ck_sugestoes_origem"),
        Index("ix_sugestoes_status_criado_em", "status", "criado_em"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    categoria: Mapped[str] = mapped_column(String(20), nullable=False, default="ajuste")
    tela: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="nova", server_default="nova")
    resposta: Mapped[str | None] = mapped_column(Text, nullable=True)
    origem: Mapped[str] = mapped_column(String(10), nullable=False, default="web", server_default="web")
    token_nome: Mapped[str | None] = mapped_column(String(100), nullable=True)
    autor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    autor: Mapped[Usuario | None] = relationship(lazy="joined")

    @property
    def autor_nome(self) -> str | None:
        return self.autor.nome if self.autor else None
