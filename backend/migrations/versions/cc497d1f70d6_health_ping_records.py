"""health_ping_records

Revision ID: cc497d1f70d6
Revises: jobs_001_scaffold_0001
Create Date: 2026-12-06 12:43:57.124683
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "cc497d1f70d6"
down_revision = "jobs_001_scaffold_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "health_ping_records",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_health_ping_records_job_id", "health_ping_records", ["job_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_health_ping_records_job_id", table_name="health_ping_records")
    op.drop_table("health_ping_records")
