"""Rebuildable PostgreSQL lexical evidence index; no external model required."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_000008"
down_revision = "20261213_000007"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("evidence_chunks",
        sa.Column("evidence_id", sa.String(36), sa.ForeignKey("source_evidences.id"), primary_key=True),
        sa.Column("ordinal", sa.Integer(), primary_key=True),
        sa.Column("start_char", sa.Integer(), nullable=False),
        sa.Column("end_char", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.CheckConstraint("ordinal >= 0 AND start_char >= 0 AND end_char > start_char AND end_char-start_char <= 4000",
                           name="ck_evidence_chunk_bounds"))
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""CREATE INDEX ix_evidence_lexical ON evidence_chunks USING gin
            (to_tsvector('simple'::regconfig, text))""")


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.drop_index("ix_evidence_lexical", table_name="evidence_chunks")
    op.drop_table("evidence_chunks")
