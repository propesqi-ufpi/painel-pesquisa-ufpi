"""Sessões e mensagens do chatbot.

Revision ID: f0a1b2c3d4e5
Revises: e9f0a1b2c3d4
"""
from alembic import op
import sqlalchemy as sa

revision = "f0a1b2c3d4e5"
down_revision = "e9f0a1b2c3d4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "chat_sessoes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("titulo", sa.String(80)),
        sa.Column("criada_em", sa.DateTime, nullable=False),
        sa.Column("atualizada_em", sa.DateTime, nullable=False),
    )
    op.create_index("ix_chat_sessoes_atualizada_em", "chat_sessoes", ["atualizada_em"])
    op.create_table(
        "chat_mensagens",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("sessao_id", sa.String(36),
                  sa.ForeignKey("chat_sessoes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("papel", sa.String(10), nullable=False),
        sa.Column("texto", sa.Text, nullable=False),
        sa.Column("consulta", sa.Text),
        sa.Column("fontes", sa.JSON),
        sa.Column("encaminhada", sa.Boolean, nullable=False),
        sa.Column("avaliacao", sa.Integer),
        sa.Column("tokens_entrada", sa.Integer),
        sa.Column("tokens_saida", sa.Integer),
        sa.Column("criada_em", sa.DateTime, nullable=False),
    )
    op.create_index("ix_chat_mensagens_sessao_id", "chat_mensagens", ["sessao_id"])


def downgrade():
    op.drop_table("chat_mensagens")
    op.drop_table("chat_sessoes")
