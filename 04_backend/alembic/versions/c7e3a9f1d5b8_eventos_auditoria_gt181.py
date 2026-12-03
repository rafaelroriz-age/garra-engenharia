"""eventos_auditoria_gt181

GT181 (contrato revisado, cláusula 8.3; `AGENTS_CLIENTE.md` §11; análise A-96): tabela
`eventos_auditoria` da trilha de auditoria das gravações (quem, quando, entidade, ação e diff
`{campo: [anterior, novo]}` em JSONB). `usuario_id` com `ON DELETE SET NULL`; `entidade_id` sem FK
(o evento sobrevive à exclusão do registro). Índices por `(entidade, entidade_id)` e por `ocorrido_em`.

`downgrade()` remove a tabela (e seus índices).

Revision ID: c7e3a9f1d5b8
Revises: b4e8d2a6f0c3
Create Date: 2026-12-02 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c7e3a9f1d5b8"
down_revision: str | Sequence[str] | None = "b4e8d2a6f0c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "eventos_auditoria",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("ocorrido_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("entidade", sa.String(length=60), nullable=False),
        sa.Column("entidade_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("acao", sa.String(length=20), nullable=False),
        sa.Column("alteracoes", postgresql.JSONB(), nullable=False),
        sa.Column("origem", sa.String(length=30), server_default="web", nullable=False),
        sa.CheckConstraint(
            "acao IN ('criar', 'alterar', 'excluir', 'aprovar', 'emitir')", name="ck_eventos_auditoria_acao"
        ),
    )
    op.create_index("ix_eventos_auditoria_entidade", "eventos_auditoria", ["entidade", "entidade_id"])
    op.create_index("ix_eventos_auditoria_ocorrido_em", "eventos_auditoria", ["ocorrido_em"])


def downgrade() -> None:
    op.drop_index("ix_eventos_auditoria_ocorrido_em", table_name="eventos_auditoria")
    op.drop_index("ix_eventos_auditoria_entidade", table_name="eventos_auditoria")
    op.drop_table("eventos_auditoria")
