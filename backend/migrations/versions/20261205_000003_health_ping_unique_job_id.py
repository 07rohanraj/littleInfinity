"""make health_ping_records.job_id unique

Revision ID: 20261205_000003
Revises: 20261205_000002
Create Date: 2026-12-12
"""
from alembic import op

revision = "20261205_000003"
down_revision = "20261205_000002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("health_ping_records") as batch_op:
        batch_op.drop_index("ix_health_ping_records_job_id")
        batch_op.create_index("ix_health_ping_records_job_id", ["job_id"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("health_ping_records") as batch_op:
        batch_op.drop_index("ix_health_ping_records_job_id")
        batch_op.create_index("ix_health_ping_records_job_id", ["job_id"], unique=False)
