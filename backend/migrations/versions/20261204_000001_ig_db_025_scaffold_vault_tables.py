"""IG-DB-025 scaffold vault tables (review draft)

Revision ID: ig_db_025_scaffold_0001
Revises: None
Create Date: 2026-12-04
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "ig_db_025_scaffold_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_accounts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("external_account_key", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("provider", "external_account_key", name="uq_source_accounts_provider_key"),
    )
    op.create_table(
        "actors",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_account_id", sa.String(length=36), sa.ForeignKey("source_accounts.id"), nullable=True),
        sa.Column("actor_kind", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "actor_aliases",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("actor_id", sa.String(length=36), sa.ForeignKey("actors.id"), nullable=False),
        sa.Column("alias_value", sa.Text(), nullable=False),
        sa.Column("source_selector", sa.Text(), nullable=True),
        sa.Column("review_state", sa.String(length=32), nullable=False, server_default="provisional"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "import_batches",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_account_id", sa.String(length=36), sa.ForeignKey("source_accounts.id"), nullable=True),
        sa.Column("parser_version", sa.String(length=128), nullable=False),
        sa.Column("policy_version", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "source_files",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("import_batch_id", sa.String(length=36), sa.ForeignKey("import_batches.id"), nullable=False),
        sa.Column("relative_path", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=True),
        sa.Column("file_kind", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "source_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("import_batch_id", sa.String(length=36), sa.ForeignKey("import_batches.id"), nullable=False),
        sa.Column("source_account_id", sa.String(length=36), sa.ForeignKey("source_accounts.id"), nullable=True),
        sa.Column("source_record_key", sa.Text(), nullable=False),
        sa.Column("source_kind", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_precision", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "source_account_id",
            "source_record_key",
            name="uq_source_records_account_key",
        ),
    )
    op.create_table(
        "source_evidences",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_record_id", sa.String(length=36), sa.ForeignKey("source_records.id"), nullable=False),
        sa.Column("selector", sa.Text(), nullable=False),
        sa.Column("checksum", sa.String(length=128), nullable=True),
        sa.Column("transform_version", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "supported_observations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_record_id", sa.String(length=36), sa.ForeignKey("source_records.id"), nullable=False),
        sa.Column("observation_type", sa.String(length=64), nullable=False),
        sa.Column("value_text", sa.Text(), nullable=True),
        sa.Column("unit", sa.String(length=64), nullable=True),
        sa.Column("time_window_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_window_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_precision", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "collection_snapshots",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_account_id", sa.String(length=36), sa.ForeignKey("source_accounts.id"), nullable=True),
        sa.Column("import_batch_id", sa.String(length=36), sa.ForeignKey("import_batches.id"), nullable=False),
        sa.Column("snapshot_key", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "collection_members",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("collection_snapshot_id", sa.String(length=36), sa.ForeignKey("collection_snapshots.id"), nullable=False),
        sa.Column("member_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("collection_snapshot_id", "member_key", name="uq_collection_members_snapshot_member"),
    )
    op.create_table(
        "media_references",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_record_id", sa.String(length=36), sa.ForeignKey("source_records.id"), nullable=False),
        sa.Column("selector", sa.Text(), nullable=False),
        sa.Column("availability", sa.String(length=32), nullable=False, server_default="unknown"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "review_corrections",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=36), nullable=False),
        sa.Column("correction_note", sa.Text(), nullable=True),
        sa.Column("review_state", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("review_corrections")
    op.drop_table("media_references")
    op.drop_table("collection_members")
    op.drop_table("collection_snapshots")
    op.drop_table("supported_observations")
    op.drop_table("source_evidences")
    op.drop_table("source_records")
    op.drop_table("source_files")
    op.drop_table("import_batches")
    op.drop_table("actor_aliases")
    op.drop_table("actors")
    op.drop_table("source_accounts")
