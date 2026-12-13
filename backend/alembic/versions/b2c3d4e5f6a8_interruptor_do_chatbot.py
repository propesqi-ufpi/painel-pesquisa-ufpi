"""Liga e desliga do assistente e contagem diária de perguntas.

Revision ID: b2c3d4e5f6a8
Revises: a1b2c3d4e5f7
"""
from alembic import op
import sqlalchemy as sa

revision = "b2c3d4e5f6a8"
down_revision = "a1b2c3d4e5f7"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "chat_configuracao",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ligado", sa.Boolean, nullable=False),
        sa.Column("mensagem", sa.Text, nullable=False),
        sa.Column("teto_diario", sa.Integer, nullable=False),
        sa.Column("atualizado_por", sa.String(80)),
        sa.Column("atualizado_em", sa.DateTime, nullable=False),
    )
    op.create_table(
        "chat_uso",
        sa.Column("dia", sa.Date, primary_key=True),
        sa.Column("perguntas", sa.Integer, nullable=False),
    )


def downgrade():
    op.drop_table("chat_uso")
    op.drop_table("chat_configuracao")
