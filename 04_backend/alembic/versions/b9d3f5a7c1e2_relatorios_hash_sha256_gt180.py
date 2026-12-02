"""relatorios_hash_sha256_gt180

GT180 (pedido do cliente, `00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §7): o relatório
emitido guarda o SHA-256 do PDF e do DOCX. Colunas nullable, sem backfill: relatórios
anteriores à migration ficam com `NULL`.

`downgrade()` remove só as duas colunas criadas aqui.

Revision ID: b9d3f5a7c1e2
Revises: a8c4e2f6d1b3
Create Date: 2026-12-02 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b9d3f5a7c1e2"
down_revision: str | Sequence[str] | None = "a8c4e2f6d1b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("relatorios", sa.Column("pdf_sha256", sa.String(length=64), nullable=True))
    op.add_column("relatorios", sa.Column("docx_sha256", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("relatorios", "docx_sha256")
    op.drop_column("relatorios", "pdf_sha256")
