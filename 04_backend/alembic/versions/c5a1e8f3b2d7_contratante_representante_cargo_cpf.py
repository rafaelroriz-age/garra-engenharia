"""contratante_representante_cargo_cpf

Cargo e CPF do representante legal do contratante (`responsaveis`), que o cabeçalho do laudo e
do RFO citam ("representado pela Síndica Sra. ..."). Colunas nullable, sem default nem backfill.

`downgrade()` remove exatamente as colunas criadas aqui.

Revision ID: c5a1e8f3b2d7
Revises: b4d9e2a7c1f3
Create Date: 2026-12-17 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c5a1e8f3b2d7"
down_revision: str | Sequence[str] | None = "b4d9e2a7c1f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("responsaveis", sa.Column("representante_legal_cargo", sa.String(length=80), nullable=True))
    op.add_column("responsaveis", sa.Column("representante_legal_cpf", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("responsaveis", "representante_legal_cpf")
    op.drop_column("responsaveis", "representante_legal_cargo")
