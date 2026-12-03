"""tokens_acesso_gt183

GT183 (`00_docs/cliente_sugestoes/Especificacao_Integracao_Claude.md` §2.3 e §8): tabela
`tokens_acesso` dos tokens de acesso pessoais. Guarda só o prefixo visível e o SHA-256 do
segredo; `escopo` fechado por CheckConstraint (hoje só `leitura`).

`downgrade()` remove a tabela (e seus índices).

Revision ID: b4e8d2a6f0c3
Revises: b9d3f5a7c1e2
Create Date: 2026-12-02 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "b4e8d2a6f0c3"
down_revision: str | Sequence[str] | None = "b9d3f5a7c1e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tokens_acesso",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("prefixo", sa.String(length=8), nullable=False),
        sa.Column("hash", sa.String(length=64), nullable=False),
        sa.Column("escopo", sa.String(length=30), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revogado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_uso_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("escopo IN ('leitura')", name="ck_tokens_acesso_escopo"),
        sa.UniqueConstraint("prefixo", name="uq_tokens_acesso_prefixo"),
    )
    op.create_index("ix_tokens_acesso_usuario_id", "tokens_acesso", ["usuario_id"])


def downgrade() -> None:
    op.drop_index("ix_tokens_acesso_usuario_id", table_name="tokens_acesso")
    op.drop_table("tokens_acesso")
