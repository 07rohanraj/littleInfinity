"""Retained document revisions and scoped import/outbox state.

Existing scaffold rows retain revision zero and remain outside document retrieval.
"""
import sqlalchemy as sa
from alembic import op

revision = "20261212_000004"
down_revision = "20261205_000003"
branch_labels = None
depends_on = None


def upgrade():
    additions = {
        "source_accounts": [sa.Column("policy_epoch", sa.Integer(), nullable=False, server_default="0"), sa.Column("corpus_epoch", sa.Integer(), nullable=False, server_default="0")],
        "import_batches": [sa.Column("manifest_digest", sa.String(64)), sa.Column("policy_epoch", sa.Integer(), nullable=False, server_default="0"), sa.Column("expected_units", sa.Integer(), nullable=False, server_default="0")],
        "source_files": [sa.Column("disposition", sa.String(32)), sa.Column("raw_bytes", sa.LargeBinary())],
        "source_records": [sa.Column("active_revision", sa.Integer(), nullable=False, server_default="0"), sa.Column("excluded", sa.Boolean(), nullable=False, server_default=sa.false())],
        "source_evidences": [sa.Column("revision", sa.Integer(), nullable=False, server_default="0"), sa.Column("raw_bytes", sa.LargeBinary()), sa.Column("text", sa.Text()), sa.Column("title", sa.Text()), sa.Column("author_role", sa.String(32), nullable=False, server_default="unknown")],
    }
    for table, columns in additions.items():
        for column in columns:
            op.add_column(table, column)
    op.create_index("uq_document_evidence_revision", "source_evidences", ["source_record_id", "revision"], unique=True,
                    postgresql_where=sa.text("revision > 0"), sqlite_where=sa.text("revision > 0"))
    op.create_table("vault_changes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("source_accounts.id"), nullable=False),
        sa.Column("record_id", sa.String(36), sa.ForeignKey("source_records.id"), nullable=False),
        sa.Column("corpus_epoch", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_vault_changes_account_id", "vault_changes", ["account_id"])


def downgrade():
    # Destructive only on an explicitly disposable test DB; real rollback is restore.
    op.drop_table("vault_changes")
    op.drop_index("uq_document_evidence_revision", table_name="source_evidences")
    for table, columns in {
        "source_evidences": ["author_role", "title", "text", "raw_bytes", "revision"],
        "source_records": ["excluded", "active_revision"],
        "source_files": ["raw_bytes", "disposition"],
        "import_batches": ["expected_units", "policy_epoch", "manifest_digest"],
        "source_accounts": ["corpus_epoch", "policy_epoch"],
    }.items():
        for column in columns:
            op.drop_column(table, column)
