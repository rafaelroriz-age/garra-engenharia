"""sugestoes_cliente

Cria `sugestoes` (canal de sugestões do cliente, tela e MCP) e libera o escopo `sugestao` em
`tokens_acesso`: lê o que o dono lê e só escreve em `POST /api/v1/sugestoes`.

`downgrade()` rebaixa os tokens `sugestao` para `leitura` (nunca amplia acesso) e apaga a tabela.

Revision ID: e9b4c7a2d6f1
Revises: c5a1e8f3b2d7
Create Date: 2026-12-26 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "e9b4c7a2d6f1"
down_revision: str | Sequence[str] | None = "c5a1e8f3b2d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ESCOPO = "ck_tokens_acesso_escopo"


def upgrade() -> None:
    op.create_table(
        "sugestoes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("titulo", sa.String(150), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("categoria", sa.String(20), nullable=False),
        sa.Column("tela", sa.String(100), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="nova"),
        sa.Column("resposta", sa.Text(), nullable=True),
        sa.Column("origem", sa.String(10), nullable=False, server_default="web"),
        sa.Column("token_nome", sa.String(100), nullable=True),
        sa.Column(
            "autor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "categoria IN ('funcionalidade', 'ajuste', 'erro', 'duvida', 'outro')", name="ck_sugestoes_categoria"
        ),
        sa.CheckConstraint(
            "status IN ('nova', 'em_analise', 'planejada', 'em_desenvolvimento', 'concluida', 'recusada')",
            name="ck_sugestoes_status",
        ),
        sa.CheckConstraint("origem IN ('web', 'mcp')", name="ck_sugestoes_origem"),
    )
    op.create_index("ix_sugestoes_status_criado_em", "sugestoes", ["status", "criado_em"])
    op.create_index("ix_sugestoes_autor_id", "sugestoes", ["autor_id"])

    op.drop_constraint(_ESCOPO, "tokens_acesso", type_="check")
    op.create_check_constraint(_ESCOPO, "tokens_acesso", "escopo IN ('leitura', 'sugestao', 'escrita')")


def downgrade() -> None:
    op.execute("UPDATE tokens_acesso SET escopo = 'leitura' WHERE escopo = 'sugestao'")
    op.drop_constraint(_ESCOPO, "tokens_acesso", type_="check")
    op.create_check_constraint(_ESCOPO, "tokens_acesso", "escopo IN ('leitura', 'escrita')")

    op.drop_index("ix_sugestoes_autor_id", table_name="sugestoes")
    op.drop_index("ix_sugestoes_status_criado_em", table_name="sugestoes")
    op.drop_table("sugestoes")
