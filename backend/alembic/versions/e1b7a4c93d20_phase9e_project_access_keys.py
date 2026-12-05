"""phase9e project-scoped API access keys

Revision ID: e1b7a4c93d20
Revises: d3a9c6f10b42
"""
from alembic import op
import sqlalchemy as sa

revision = "e1b7a4c93d20"
down_revision = "d3a9c6f10b42"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("projects", sa.Column("access_key_hash", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("projects", "access_key_hash")
