"""Coarse scope freshness and explicit derivative lineage foundation."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_000005"
down_revision = "20261212_000004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("derived_artifacts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("source_accounts.id"), nullable=False),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("recipe", sa.String(128), nullable=False),
        sa.Column("policy_epoch", sa.Integer(), nullable=False),
        sa.Column("corpus_epoch", sa.Integer(), nullable=False),
        sa.Column("rejected", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_derived_artifacts_account_id", "derived_artifacts", ["account_id"])
    op.create_table("artifact_evidence",
        sa.Column("artifact_id", sa.String(36), sa.ForeignKey("derived_artifacts.id"), primary_key=True),
        sa.Column("evidence_id", sa.String(36), sa.ForeignKey("source_evidences.id"), primary_key=True))
    op.create_table("artifact_dependencies",
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("derived_artifacts.id"), primary_key=True),
        sa.Column("child_id", sa.String(36), sa.ForeignKey("derived_artifacts.id"), primary_key=True))
    op.create_index("ix_artifact_dependencies_child_id", "artifact_dependencies", ["child_id"])


def downgrade():
    op.drop_table("artifact_dependencies")
    op.drop_table("artifact_evidence")
    op.drop_table("derived_artifacts")
