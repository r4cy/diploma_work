"""add platform to sessions, rename index

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-19

"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sessions",
        sa.Column(
            "platform",
            sa.String(50),
            nullable=False,
            server_default="telegram",
        ),
    )
    op.drop_index("idx_sessions_user_chat", table_name="sessions")
    op.create_index(
        "idx_sessions_platform_user_chat",
        "sessions",
        ["platform", "telegram_user_id", "telegram_chat_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_sessions_platform_user_chat", table_name="sessions"
    )
    op.create_index(
        "idx_sessions_user_chat",
        "sessions",
        ["telegram_user_id", "telegram_chat_id"],
    )
    op.drop_column("sessions", "platform")
