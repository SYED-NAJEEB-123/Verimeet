"""Add series and commitment follow-through tracker tables

Revision ID: 0002_commitment_tracker
Revises: 0001_initial_schema
Create Date: 2026-12-13
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_commitment_tracker"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "series",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_series_name", "series", ["name"])

    op.add_column(
        "meetings",
        sa.Column("series_id", sa.Integer(), sa.ForeignKey("series.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_meetings_series_id", "meetings", ["series_id"])

    op.create_table(
        "commitments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("series_id", sa.Integer(), sa.ForeignKey("series.id", ondelete="SET NULL"), nullable=True),
        sa.Column("decision_id", sa.Integer(), sa.ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("task", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(length=120), nullable=True),
        sa.Column("deadline", sa.String(length=120), nullable=True),
        sa.Column("deliverable", sa.Text(), nullable=False),
        sa.Column("source_timestamp", sa.Float(), nullable=False, server_default="0"),
        sa.Column("source_quote", sa.Text(), nullable=False),
        sa.Column("segment_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("clarity_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("clarity_breakdown", sa.JSON(), nullable=True),
        sa.Column("is_vague", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("vague_reason", sa.Text(), nullable=True),
        sa.Column("suggested_rewrite", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="Open"),
        sa.Column("evidence_snippet", sa.Text(), nullable=True),
        sa.Column("evidence_timestamp", sa.Float(), nullable=True),
        sa.Column("evidence_meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True),
        sa.Column("similarity_score", sa.Float(), nullable=True),
        sa.Column("followup_rationale", sa.Text(), nullable=True),
        sa.Column("embedding", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_commitments_meeting_id", "commitments", ["meeting_id"])
    op.create_index("ix_commitments_series_id", "commitments", ["series_id"])
    op.create_index("ix_commitments_status", "commitments", ["status"])


def downgrade() -> None:
    op.drop_table("commitments")
    op.drop_index("ix_meetings_series_id", table_name="meetings")
    op.drop_column("meetings", "series_id")
    op.drop_table("series")
