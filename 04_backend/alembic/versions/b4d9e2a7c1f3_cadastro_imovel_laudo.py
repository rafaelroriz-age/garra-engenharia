"""cadastro_imovel_laudo

Cadastro do imóvel para o laudo (reunião de alinhamento com o cliente, 2026-12): tipologia da
Tabela 1 da NBR 12721, objeto da vistoria, caracterização da unidade, matrícula, regime de
incorporação e sistemas vistoriados (`edificacoes`); nível de inspeção da NBR 16747
(`contratos`); RNP do profissional (`responsaveis`). Todas as colunas são nullable; a
migration não grava default nem faz backfill.

`downgrade()` remove exatamente as colunas criadas aqui.

Revision ID: b4d9e2a7c1f3
Revises: d8f2b6a4c0e7
Create Date: 2026-12-17 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "b4d9e2a7c1f3"
down_revision: str | Sequence[str] | None = "d8f2b6a4c0e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_EDIFICACAO = (
    ("tipologia_nbr12721", sa.String(length=16)),
    ("objeto_vistoria", sa.String(length=30)),
    ("unidade_identificacao", sa.String(length=120)),
    ("unidade_pavimento", sa.String(length=60)),
    ("area_privativa_m2", sa.Float()),
    ("area_comum_m2", sa.Float()),
    ("fracao_ideal", sa.Float()),
    ("vagas_garagem", sa.Integer()),
    ("composicao_unidade", sa.Text()),
    ("idade_real_anos", sa.Integer()),
    ("estado_conservacao", sa.String(length=60)),
    ("matricula_imovel", sa.String(length=80)),
    ("regime_incorporacao", sa.String(length=120)),
    ("sistemas_vistoriados", postgresql.JSONB(astext_type=sa.Text())),
)
_CONTRATO = (("nivel_inspecao", sa.Integer()),)
_RESPONSAVEL = (("rnp", sa.String(length=30)),)
_TABELAS = (("edificacoes", _EDIFICACAO), ("contratos", _CONTRATO), ("responsaveis", _RESPONSAVEL))


def upgrade() -> None:
    for tabela, colunas in _TABELAS:
        for nome, tipo in colunas:
            op.add_column(tabela, sa.Column(nome, tipo, nullable=True))
    op.create_check_constraint(
        "ck_contratos_nivel_inspecao", "contratos", "nivel_inspecao IS NULL OR nivel_inspecao BETWEEN 1 AND 3"
    )


def downgrade() -> None:
    op.drop_constraint("ck_contratos_nivel_inspecao", "contratos", type_="check")
    for tabela, colunas in reversed(_TABELAS):
        for nome, _tipo in reversed(colunas):
            op.drop_column(tabela, nome)
