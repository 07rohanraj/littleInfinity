"""Minimal explicit reimport suppression, without retained deleted content."""
from alembic import op
import sqlalchemy as sa

revision = '20261213_000009'
down_revision = '20261213_000008'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('deletion_markers',
        sa.Column('account_id',sa.String(36),sa.ForeignKey('source_accounts.id'),primary_key=True),
        sa.Column('source_key_digest',sa.String(64),primary_key=True))


def downgrade():
    op.drop_table('deletion_markers')
