"""criar_tabela_cargas

Revision ID: c7d8e9f0a1b2
Revises: b1c2d3e4f5a6
Create Date: 2026-12-07 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c7d8e9f0a1b2'
down_revision: Union[str, Sequence[str], None] = 'b1c2d3e4f5a6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'cargas',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('realizada_em', sa.DateTime(), nullable=False),
        sa.Column('autor', sa.String(), nullable=True),
        sa.Column('arquivos', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_cargas_id'), 'cargas', ['id'], unique=False)
    op.create_index(op.f('ix_cargas_realizada_em'), 'cargas', ['realizada_em'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_cargas_realizada_em'), table_name='cargas')
    op.drop_index(op.f('ix_cargas_id'), table_name='cargas')
    op.drop_table('cargas')
