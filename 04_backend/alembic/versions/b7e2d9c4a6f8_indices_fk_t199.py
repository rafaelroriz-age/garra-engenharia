"""indices_fk_t199

Índices nas chaves estrangeiras usadas em toda leitura de campo e na lista de contratos por
edificação (o PostgreSQL não indexa FK sozinho). Só acrescenta índices; nenhum dado muda.

Revision ID: b7e2d9c4a6f8
Revises: a1d4f7c2e9b5
Create Date: 2026-12-31 00:00:00.000000

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e2d9c4a6f8"
down_revision: str | Sequence[str] | None = "a1d4f7c2e9b5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INDICES = (
    ("ix_fotos_ocorrencia_id", "fotos", "ocorrencia_id"),
    ("ix_fotos_visita_id", "fotos", "visita_id"),
    ("ix_ocorrencias_inspecao_id", "ocorrencias", "inspecao_id"),
    ("ix_contratos_edificacao_id", "contratos", "edificacao_id"),
)


def upgrade() -> None:
    """Upgrade schema."""
    for nome, tabela, coluna in INDICES:
        op.create_index(nome, tabela, [coluna])


def downgrade() -> None:
    """Downgrade schema."""
    for nome, tabela, _coluna in reversed(INDICES):
        op.drop_index(nome, table_name=tabela)
