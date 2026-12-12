"""add jobs claim token

Revision ID: 20261205_000002
Revises: cc497d1f70d6
Create Date: 2026-12-12
"""
from alembic import op
import sqlalchemy as sa

revision = "20261205_000002"
down_revision = "cc497d1f70d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("jobs", sa.Column("claim_token", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("jobs", "claim_token")
