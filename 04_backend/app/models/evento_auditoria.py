"""Modelo `EventoAuditoria` — trilha de auditoria das gravações da API (GT181).

Pedido do contrato revisado (`01_output-context/Contrato_Revisado_Garra_Software.md`, cláusula 8.3)
e do cliente (`00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §11; `Especificacao_Integracao_Claude.md`
§5); análise A-96 em `00_docs/cliente_sugestoes/analise-lacunas.md`. Cada linha diz quem fez (`usuario_id`),
quando (`ocorrido_em`), em quê (`entidade` + `entidade_id`), o quê (`acao`) e o diff
(`alteracoes`: `{campo: [anterior, novo]}`).

`entidade_id` não tem FK: o evento sobrevive à exclusão do registro auditado. `usuario_id` tem FK com
`ON DELETE SET NULL`, para que apagar um usuário não apague (nem bloqueie) a trilha. Os eventos são
gravados por `app.services.auditoria_service`, na mesma transação da gravação auditada.
"""
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

ACOES_AUDITORIA = ("criar", "alterar", "excluir", "aprovar", "emitir")


class EventoAuditoria(Base):
    __tablename__ = "eventos_auditoria"
    __table_args__ = (
        CheckConstraint(
            "acao IN ('criar', 'alterar', 'excluir', 'aprovar', 'emitir')", name="ck_eventos_auditoria_acao"
        ),
        Index("ix_eventos_auditoria_entidade", "entidade", "entidade_id"),
        Index("ix_eventos_auditoria_ocorrido_em", "ocorrido_em"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )
    ocorrido_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    entidade: Mapped[str] = mapped_column(String(60), nullable=False)
    entidade_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    acao: Mapped[str] = mapped_column(String(20), nullable=False)
    alteracoes: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    origem: Mapped[str] = mapped_column(String(30), nullable=False, default="web", server_default="web")
