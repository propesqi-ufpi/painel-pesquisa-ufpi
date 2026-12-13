"""Texto de orientação do assistente, com versões.

Revision ID: a1b2c3d4e5f7
Revises: f0a1b2c3d4e5
"""
from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f7"
down_revision = "f0a1b2c3d4e5"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "chat_orientacoes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("instrucoes", sa.Text, nullable=False),
        sa.Column("informacoes", sa.Text, nullable=False),
        sa.Column("atualizado_por", sa.String(80)),
        sa.Column("atualizado_em", sa.DateTime, nullable=False),
    )


def downgrade():
    op.drop_table("chat_orientacoes")
