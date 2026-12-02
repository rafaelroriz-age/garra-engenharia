"""cadastro_campos_cliente_gt175

GT175 (pedido do cliente, `00_docs/cliente_sugestoes/AGENTS_CLIENTE.md` §6): mais dados do
local do serviço (`edificacoes`), do contrato (`contratos`) e do contratante (`responsaveis`).
Todas as colunas são nullable; a migration não grava default nem faz backfill.

`downgrade()` remove exatamente as colunas criadas aqui.

Revision ID: a8c4e2f6d1b3
Revises: d3e7a1c5f9b2
Create Date: 2026-12-02 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a8c4e2f6d1b3"
down_revision: str | Sequence[str] | None = "d3e7a1c5f9b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_EDIFICACAO = (
    ("bairro", sa.String(length=120)),
    ("ano_construcao", sa.Integer()),
    ("numero_pavimentos", sa.Integer()),
    ("numero_unidades", sa.Integer()),
    ("area_terreno_m2", sa.Float()),
    ("contato_local_nome", sa.String(length=120)),
    ("contato_local_telefone", sa.String(length=40)),
    ("orientacoes_acesso", sa.Text()),
)
_CONTRATO = (
    ("data_assinatura", sa.Date()),
    ("valor_contrato", sa.Numeric(precision=14, scale=2)),
)
_RESPONSAVEL = (
    ("endereco", sa.Text()),
    ("representante_legal", sa.String(length=160)),
)
_TABELAS = (("edificacoes", _EDIFICACAO), ("contratos", _CONTRATO), ("responsaveis", _RESPONSAVEL))


def upgrade() -> None:
    for tabela, colunas in _TABELAS:
        for nome, tipo in colunas:
            op.add_column(tabela, sa.Column(nome, tipo, nullable=True))


def downgrade() -> None:
    for tabela, colunas in reversed(_TABELAS):
        for nome, _tipo in reversed(colunas):
            op.drop_column(tabela, nome)
