"""tokens_acesso_escopo_escrita

Libera o escopo `escrita` em `tokens_acesso` (MCP do Garra: criar visita/ocorrência, emitir
relatório). Troca o CheckConstraint `ck_tokens_acesso_escopo` de ('leitura') para
('leitura', 'escrita').

`downgrade()` rebaixa os tokens `escrita` para `leitura` (nunca amplia acesso) e restaura o
constraint antigo.

Revision ID: d8f2b6a4c0e7
Revises: c7e3a9f1d5b8
Create Date: 2026-12-03 00:00:00.000000

"""
from collections.abc import Sequence

from alembic import op

revision: str = "d8f2b6a4c0e7"
down_revision: str | Sequence[str] | None = "c7e3a9f1d5b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NOME = "ck_tokens_acesso_escopo"


def upgrade() -> None:
    op.drop_constraint(_NOME, "tokens_acesso", type_="check")
    op.create_check_constraint(_NOME, "tokens_acesso", "escopo IN ('leitura', 'escrita')")


def downgrade() -> None:
    op.execute("UPDATE tokens_acesso SET escopo = 'leitura' WHERE escopo = 'escrita'")
    op.drop_constraint(_NOME, "tokens_acesso", type_="check")
    op.create_check_constraint(_NOME, "tokens_acesso", "escopo IN ('leitura')")
