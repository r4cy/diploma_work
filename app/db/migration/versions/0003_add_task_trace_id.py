"""add trace id to tasks

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-02

"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("trace_id", sa.String(64), nullable=True))
    op.create_index("ix_tasks_trace_id", "tasks", ["trace_id"])


def downgrade() -> None:
    op.drop_index("ix_tasks_trace_id", table_name="tasks")
    op.drop_column("tasks", "trace_id")
