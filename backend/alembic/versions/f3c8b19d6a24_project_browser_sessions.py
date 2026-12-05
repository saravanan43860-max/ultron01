"""project-scoped opaque browser sessions

Revision ID: f3c8b19d6a24
Revises: e1b7a4c93d20
"""
from alembic import op
import sqlalchemy as sa

revision = "f3c8b19d6a24"
down_revision = "e1b7a4c93d20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "project_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("session_hash", sa.String(length=64), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("project_access_key_hash", sa.String(length=64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_hash"),
    )
    op.create_index("ix_project_sessions_expires_at", "project_sessions", ["expires_at"])
    op.create_index("ix_project_sessions_project_id", "project_sessions", ["project_id"])
    op.create_index("ix_project_sessions_session_hash", "project_sessions", ["session_hash"])


def downgrade() -> None:
    op.drop_index("ix_project_sessions_session_hash", table_name="project_sessions")
    op.drop_index("ix_project_sessions_project_id", table_name="project_sessions")
    op.drop_index("ix_project_sessions_expires_at", table_name="project_sessions")
    op.drop_table("project_sessions")
