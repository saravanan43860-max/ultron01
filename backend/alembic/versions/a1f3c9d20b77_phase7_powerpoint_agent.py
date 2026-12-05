"""phase7 powerpoint agent

Revision ID: a1f3c9d20b77
Revises: 56de75b80ba1
"""
from alembic import op
import sqlalchemy as sa

revision = 'a1f3c9d20b77'
down_revision = '56de75b80ba1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'presentations',
        sa.Column('project_id', sa.Uuid(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('workspace_id', sa.String(length=64), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('slide_count', sa.Integer(), nullable=False),
        sa.Column('spec', sa.JSON(), nullable=False),
        sa.Column('last_result', sa.JSON(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_presentations_project_id'), 'presentations', ['project_id'])
    op.create_index(op.f('ix_presentations_workspace_id'), 'presentations', ['workspace_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_presentations_workspace_id'), table_name='presentations')
    op.drop_index(op.f('ix_presentations_project_id'), table_name='presentations')
    op.drop_table('presentations')
