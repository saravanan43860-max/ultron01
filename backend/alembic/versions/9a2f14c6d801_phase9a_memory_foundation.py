"""phase9a project memory foundation

Revision ID: 9a2f14c6d801
Revises: c7e4b1a9f302
"""
from alembic import op
import sqlalchemy as sa

revision = "9a2f14c6d801"
down_revision = "c7e4b1a9f302"
branch_labels = None
depends_on = None

_MEMORY_TYPES = ("user_preference", "project_context", "decision", "fact", "instruction")


def upgrade() -> None:
    op.create_table(
        "memories",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=True),
        sa.Column("memory_type", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("importance", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "memory_type IN ('user_preference', 'project_context', 'decision', 'fact', 'instruction')",
            name="memory_type",
        ),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_memories_project_id"), "memories", ["project_id"])
    op.create_index(op.f("ix_memories_conversation_id"), "memories", ["conversation_id"])
    op.create_index(op.f("ix_memories_memory_type"), "memories", ["memory_type"])


def downgrade() -> None:
    op.drop_index(op.f("ix_memories_memory_type"), table_name="memories")
    op.drop_index(op.f("ix_memories_conversation_id"), table_name="memories")
    op.drop_index(op.f("ix_memories_project_id"), table_name="memories")
    op.drop_table("memories")
