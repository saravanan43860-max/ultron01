"""phase8 image agent

Revision ID: c7e4b1a9f302
Revises: a1f3c9d20b77
"""
from alembic import op
import sqlalchemy as sa

revision = 'c7e4b1a9f302'
down_revision = 'a1f3c9d20b77'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'image_assets',
        sa.Column('project_id', sa.Uuid(), nullable=False),
        sa.Column('operation', sa.String(length=20), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('workspace_id', sa.String(length=64), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('width', sa.Integer(), nullable=False),
        sa.Column('height', sa.Integer(), nullable=False),
        sa.Column('format', sa.String(length=10), nullable=False),
        sa.Column('spec', sa.JSON(), nullable=False),
        sa.Column('last_result', sa.JSON(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_image_assets_project_id'), 'image_assets', ['project_id'])
    op.create_index(op.f('ix_image_assets_workspace_id'), 'image_assets', ['workspace_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_image_assets_workspace_id'), table_name='image_assets')
    op.drop_index(op.f('ix_image_assets_project_id'), table_name='image_assets')
    op.drop_table('image_assets')
