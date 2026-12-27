"""Contas e senha (DEC-77): versão de sessão, senha provisória, e-mail único sem caixa e tokens de redefinição.

Revision ID: a1d4f7c2e9b5
Revises: e9b4c7a2d6f1
"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "a1d4f7c2e9b5"
down_revision: str | Sequence[str] | None = "e9b4c7a2d6f1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    repetidos = op.get_bind().execute(
        sa.text("SELECT string_agg(id::text, ', ') FROM usuarios GROUP BY lower(email) HAVING count(*) > 1")
    ).scalars().all()
    if repetidos:
        # Mesclar contas é decisão de gente: a migration para sem alterar nada.
        raise RuntimeError(
            "Há contas com o mesmo e-mail, diferindo só em maiúsculas (ids: "
            + " | ".join(repetidos)
            + "). Ajuste o e-mail de uma delas e rode de novo."
        )

    op.add_column("usuarios", sa.Column("versao_sessao", sa.Integer(), server_default="0", nullable=False))
    op.add_column("usuarios", sa.Column("trocar_senha", sa.Boolean(), server_default="false", nullable=False))
    op.create_index("uq_usuarios_email_lower", "usuarios", [sa.text("lower(email)")], unique=True)

    op.create_table(
        "tokens_senha",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("hash", sa.String(64), nullable=False, unique=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_em", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_tokens_senha_usuario_id", "tokens_senha", ["usuario_id"])


def downgrade() -> None:
    op.drop_index("ix_tokens_senha_usuario_id", table_name="tokens_senha")
    op.drop_table("tokens_senha")
    op.drop_index("uq_usuarios_email_lower", table_name="usuarios")
    op.drop_column("usuarios", "trocar_senha")
    op.drop_column("usuarios", "versao_sessao")
