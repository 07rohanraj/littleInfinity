"""Explicit observation provenance and recipe-keyed incremental state."""
from alembic import op
import sqlalchemy as sa

revision="20261213_000007"
down_revision="20261213_000006"
branch_labels=None
depends_on=None


def upgrade():
    with op.batch_alter_table("vault_changes") as batch:
        batch.add_column(sa.Column("evidence_id",sa.String(36)))
        batch.create_foreign_key("fk_vault_change_evidence","source_evidences",["evidence_id"],["id"])
    op.add_column("derived_artifacts",sa.Column("work_key",sa.String(255),nullable=False,server_default="primary"))
    op.create_table("batch_evidence_observations",
        sa.Column("source_file_id",sa.String(36),sa.ForeignKey("source_files.id"),primary_key=True),
        sa.Column("evidence_id",sa.String(36),sa.ForeignKey("source_evidences.id"),primary_key=True))
    op.create_table("processing_cursors",
        sa.Column("account_id",sa.String(36),sa.ForeignKey("source_accounts.id"),primary_key=True),
        sa.Column("consumer",sa.String(128),primary_key=True),sa.Column("last_epoch",sa.Integer(),nullable=False))
    op.create_table("processing_units",
        sa.Column("id",sa.String(64),primary_key=True),
        sa.Column("account_id",sa.String(36),sa.ForeignKey("source_accounts.id"),nullable=False),
        sa.Column("evidence_id",sa.String(36),sa.ForeignKey("source_evidences.id"),nullable=False),
        sa.Column("recipe",sa.String(128),nullable=False),sa.Column("context_digest",sa.String(64),nullable=False),
        sa.Column("policy_epoch",sa.Integer(),nullable=False),sa.Column("state",sa.String(32),nullable=False),
        sa.Column("result",sa.Text(),nullable=False))
    op.create_index("ix_processing_units_account_id","processing_units",["account_id"])


def downgrade():
    op.drop_table("processing_units");op.drop_table("processing_cursors");op.drop_table("batch_evidence_observations")
    op.drop_column("derived_artifacts","work_key")
    with op.batch_alter_table("vault_changes") as batch:
        batch.drop_constraint("fk_vault_change_evidence",type_="foreignkey")
        batch.drop_column("evidence_id")
