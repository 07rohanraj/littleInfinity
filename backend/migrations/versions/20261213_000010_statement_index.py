"""Typed scoped knowledge query projection; legacy envelopes remain readable."""
from alembic import op
import sqlalchemy as sa

revision='20261213_000010'
down_revision='20261213_000009'
branch_labels=None
depends_on=None


def upgrade():
    op.create_index('uq_entity_id_account','entities',['id','account_id'],unique=True)
    op.create_index('uq_artifact_id_account','derived_artifacts',['id','account_id'],unique=True)
    op.create_table('knowledge_statement_index',
        sa.Column('artifact_id',sa.String(36),primary_key=True),sa.Column('account_id',sa.String(36),nullable=False),
        sa.Column('kind',sa.String(32),nullable=False),sa.Column('subject_id',sa.String(36),nullable=False),
        sa.Column('predicate',sa.String(128),nullable=False),sa.Column('value',sa.Text(),nullable=False),
        sa.Column('object_entity_id',sa.String(36)),sa.Column('certainty',sa.String(32),nullable=False),
        sa.Column('valid_from',sa.DateTime(timezone=True)),sa.Column('valid_until',sa.DateTime(timezone=True)),
        sa.Column('payload_sha256',sa.String(64),nullable=False),sa.Column('indexed_at',sa.DateTime(timezone=True),nullable=False),
        sa.ForeignKeyConstraint(['artifact_id','account_id'],['derived_artifacts.id','derived_artifacts.account_id']),
        sa.ForeignKeyConstraint(['subject_id','account_id'],['entities.id','entities.account_id']),
        sa.ForeignKeyConstraint(['object_entity_id','account_id'],['entities.id','entities.account_id']),
        sa.CheckConstraint("kind IN ('preference','belief','goal','interest','decision','event','relationship')",name='ck_statement_index_kind'),
        sa.CheckConstraint("certainty IN ('tentative','explicit','owner_confirmed')",name='ck_statement_index_certainty'),
        sa.CheckConstraint('valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from',name='ck_statement_index_time'))
    op.create_index('ix_statement_account_kind_subject','knowledge_statement_index',['account_id','kind','subject_id'])
    op.create_index('ix_statement_account_object','knowledge_statement_index',['account_id','object_entity_id'])
    op.create_index('ix_statement_account_predicate_time','knowledge_statement_index',['account_id','predicate','valid_from'])


def downgrade():
    op.drop_table('knowledge_statement_index')
    op.drop_index('uq_artifact_id_account',table_name='derived_artifacts')
    op.drop_index('uq_entity_id_account',table_name='entities')
