"""Add minutes_of_meeting table

Revision ID: 0003_minutes_of_meeting
Revises: 0002_commitment_tracker
Create Date: 2026-12-13
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_minutes_of_meeting"
down_revision: Union[str, None] = "0002_commitment_tracker"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "minutes_of_meeting",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "meeting_id",
            sa.Integer(),
            sa.ForeignKey("meetings.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_minutes_of_meeting_meeting_id", "minutes_of_meeting", ["meeting_id"])


def downgrade() -> None:
    op.drop_index("ix_minutes_of_meeting_meeting_id", table_name="minutes_of_meeting")
    op.drop_table("minutes_of_meeting")
