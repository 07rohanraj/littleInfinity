"""Canonical source identities and reversible, reviewed entity links."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_000006"
down_revision = "20261213_000005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("entities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("source_accounts.id"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('person','organization','project','document','topic')", name="ck_entities_kind"))
    op.create_index("ix_entities_account_id", "entities", ["account_id"])
    op.create_table("entity_source_identities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("source_accounts.id"), nullable=False),
        sa.Column("entity_id", sa.String(36), sa.ForeignKey("entities.id"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("key_scheme", sa.String(64), nullable=False),
        sa.Column("source_key", sa.Text(), nullable=False),
        sa.Column("source_key_digest", sa.String(64), nullable=False),
        sa.UniqueConstraint("account_id", "kind", "key_scheme", "source_key_digest", name="uq_entity_source_identity"))
    op.create_table("entity_aliases",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("entity_id", sa.String(36), sa.ForeignKey("entities.id"), nullable=False),
        sa.Column("evidence_id", sa.String(36), sa.ForeignKey("source_evidences.id"), nullable=False),
        sa.Column("alias_value", sa.Text(), nullable=False),
        sa.Column("normalized_value", sa.String(512), nullable=False),
        sa.UniqueConstraint("entity_id", "evidence_id", "normalized_value", name="uq_entity_alias_evidence"))
    op.create_index("ix_entity_aliases_entity_id", "entity_aliases", ["entity_id"])
    op.create_index("ix_entity_aliases_normalized_value", "entity_aliases", ["normalized_value"])
    op.create_table("identity_resolutions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("left_id", sa.String(36), sa.ForeignKey("entities.id"), nullable=False),
        sa.Column("right_id", sa.String(36), sa.ForeignKey("entities.id"), nullable=False),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("left_policy_epoch", sa.Integer(), nullable=False),
        sa.Column("right_policy_epoch", sa.Integer(), nullable=False),
        sa.Column("basis", sa.String(32), nullable=False),
        sa.UniqueConstraint("left_id", "right_id", name="uq_identity_resolution_pair"),
        sa.CheckConstraint("left_id < right_id", name="ck_identity_resolution_order"),
        sa.CheckConstraint("state IN ('proposed','accepted','rejected','retracted')", name="ck_identity_resolution_state"))
    op.create_table("identity_resolution_evidence",
        sa.Column("resolution_id", sa.String(36), sa.ForeignKey("identity_resolutions.id"), primary_key=True),
        sa.Column("evidence_id", sa.String(36), sa.ForeignKey("source_evidences.id"), primary_key=True))
    op.create_table("identity_resolution_revisions",
        sa.Column("resolution_id", sa.String(36), sa.ForeignKey("identity_resolutions.id"), primary_key=True),
        sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("basis", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade():
    for table in ("identity_resolution_revisions", "identity_resolution_evidence", "identity_resolutions",
                  "entity_aliases", "entity_source_identities", "entities"):
        op.drop_table(table)
