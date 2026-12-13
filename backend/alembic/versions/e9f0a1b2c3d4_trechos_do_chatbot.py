"""trechos dos documentos para o chatbot

Revision ID: e9f0a1b2c3d4
Revises: d8e9f0a1b2c3
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "e9f0a1b2c3d4"
down_revision: Union[str, Sequence[str], None] = "d8e9f0a1b2c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.execute("CREATE TEXT SEARCH CONFIGURATION pt_sem_acento (COPY = portuguese)")
    op.execute(
        "ALTER TEXT SEARCH CONFIGURATION pt_sem_acento "
        "ALTER MAPPING FOR hword, hword_part, word WITH unaccent, portuguese_stem"
    )
    # Sem acento, o stemmer não liga "inscrições" a "inscrição": o plural em
    # -ões vira -ão antes, no índice e na pergunta.
    op.execute(r"""
        CREATE FUNCTION chat_normalizar(texto text) RETURNS text
        LANGUAGE sql IMMUTABLE PARALLEL SAFE
        AS $$ SELECT regexp_replace(lower(texto), '[õo]es\M', 'ão', 'g') $$
    """)
    op.create_table(
        "chat_documentos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("titulo", sa.String(300), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("programa", sa.String(20)),
        sa.Column("data_publicacao", sa.Date),
        sa.Column("url_oficial", sa.Text),
        sa.Column("ativo", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("chave", sa.String(300), nullable=False, unique=True),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("tamanho", sa.Integer, nullable=False),
        sa.Column("texto_revisado", sa.Text),
        sa.Column("estado", sa.String(12), nullable=False, server_default="pendente"),
        sa.Column("atualizado_por", sa.String(80)),
        sa.Column("atualizado_em", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "doc_trechos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("documento_id", sa.Integer,
                  sa.ForeignKey("chat_documentos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("documento", sa.String(300), nullable=False),
        sa.Column("pagina", sa.Integer, nullable=False),
        sa.Column("secao", sa.String(300)),
        sa.Column("texto", sa.Text, nullable=False),
        # O título entra na busca para "PIBITI" achar o edital certo.
        sa.Column("busca", postgresql.TSVECTOR, sa.Computed(
            "setweight(to_tsvector('pt_sem_acento'::regconfig, chat_normalizar(documento)), 'A') || "
            "setweight(to_tsvector('pt_sem_acento'::regconfig, chat_normalizar(coalesce(secao, ''))), 'B') || "
            "to_tsvector('pt_sem_acento'::regconfig, chat_normalizar(texto))",
            persisted=True,
        )),
    )
    op.create_index("ix_doc_trechos_busca", "doc_trechos", ["busca"], postgresql_using="gin")


def downgrade() -> None:
    op.drop_table("doc_trechos")
    op.drop_table("chat_documentos")
    op.execute("DROP TEXT SEARCH CONFIGURATION pt_sem_acento")
    op.execute("DROP FUNCTION IF EXISTS chat_normalizar(text)")
