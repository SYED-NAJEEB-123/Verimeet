"""Initial VeriMeet schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-06
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from app.models.types import EmbeddingVector

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="Member"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False, unique=True),
    )
    op.create_index("ix_tags_name", "tags", ["name"])

    op.create_table(
        "meetings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("meeting_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.String(length=512), nullable=True),
        sa.Column("audio_url", sa.String(length=512), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status_message", sa.String(length=255), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_meetings_title", "meetings", ["title"])
    op.create_index("ix_meetings_status", "meetings", ["status"])

    op.create_table(
        "meeting_tags",
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "transcripts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("segment_index", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(length=120), nullable=False),
        sa.Column("start_time", sa.Float(), nullable=False, server_default="0"),
        sa.Column("end_time", sa.Float(), nullable=False, server_default="0"),
        sa.Column("text", sa.Text(), nullable=False),
    )
    op.create_index("ix_transcripts_meeting_id", "transcripts", ["meeting_id"])

    op.create_table(
        "summaries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("overview", sa.Text(), nullable=False),
        sa.Column("key_topics", sa.JSON(), nullable=False),
        sa.Column("talk_time_share", sa.JSON(), nullable=False),
    )

    op.create_table(
        "decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic", sa.String(length=200), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("source_quote", sa.Text(), nullable=False),
        sa.Column("speaker", sa.String(length=120), nullable=True),
        sa.Column("segment_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("timestamp_start", sa.Float(), nullable=False, server_default="0"),
        sa.Column("timestamp_end", sa.Float(), nullable=False, server_default="0"),
        sa.Column("evidence_span", sa.JSON(), nullable=True),
        sa.Column("grounding_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("possible_hallucination", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("consensus_label", sa.String(length=32), nullable=False, server_default="IMPLICIT"),
        sa.Column("consensus_score", sa.Float(), nullable=False, server_default="50"),
        sa.Column("consensus_breakdown", sa.JSON(), nullable=True),
        sa.Column("embedding", EmbeddingVector(64), nullable=True),
        sa.Column("review_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_decisions_meeting_id", "decisions", ["meeting_id"])
    op.create_index("ix_decisions_consensus_label", "decisions", ["consensus_label"])

    op.create_table(
        "decision_flags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("decision_id", sa.Integer(), sa.ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("prior_decision_id", sa.Integer(), sa.ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("flag_type", sa.String(length=32), nullable=False),
        sa.Column("similarity_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "stance_tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("decision_id", sa.Integer(), sa.ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("segment_index", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(length=120), nullable=False),
        sa.Column("timestamp_start", sa.Float(), nullable=False, server_default="0"),
        sa.Column("quote", sa.Text(), nullable=False),
        sa.Column("stance", sa.String(length=24), nullable=False),
        sa.Column("hedging_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("rationale", sa.Text(), nullable=False),
    )

    op.create_table(
        "objections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("decision_id", sa.Integer(), sa.ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("segment_index", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(length=120), nullable=False),
        sa.Column("timestamp_start", sa.Float(), nullable=False, server_default="0"),
        sa.Column("quote", sa.Text(), nullable=False),
        sa.Column("resolution_status", sa.String(length=24), nullable=False, server_default="ignored"),
        sa.Column("resolved_by_segment_index", sa.Integer(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=False),
    )

    op.create_table(
        "action_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("task_text", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(length=120), nullable=True),
        sa.Column("due_date_text", sa.String(length=120), nullable=True),
        sa.Column("source_quote", sa.Text(), nullable=False),
        sa.Column("speaker", sa.String(length=120), nullable=True),
        sa.Column("segment_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("timestamp_start", sa.Float(), nullable=False, server_default="0"),
        sa.Column("timestamp_end", sa.Float(), nullable=False, server_default="0"),
        sa.Column("evidence_span", sa.JSON(), nullable=True),
        sa.Column("grounding_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("possible_hallucination", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("commitment_type", sa.String(length=32), nullable=False, server_default="SOFT"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="50"),
        sa.Column("needs_clarification", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("commitment_signals", sa.JSON(), nullable=True),
        sa.Column("embedding", EmbeddingVector(64), nullable=True),
        sa.Column("is_zombie", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("review_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("action_item_id", sa.Integer(), sa.ForeignKey("action_items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True),
        sa.Column("assignee_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("owner_name", sa.String(length=120), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="Todo"),
        sa.Column("priority", sa.String(length=24), nullable=False, server_default="Medium"),
        sa.Column("due_date", sa.String(length=64), nullable=True),
        sa.Column("is_zombie", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("commitment_type", sa.String(length=32), nullable=False, server_default="FIRM"),
        sa.Column("commitment_confidence", sa.Float(), nullable=False, server_default="80"),
        sa.Column("completed_on_time", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tasks_status", "tasks", ["status"])


def downgrade() -> None:
    op.drop_table("tasks")
    op.drop_table("action_items")
    op.drop_table("objections")
    op.drop_table("stance_tags")
    op.drop_table("decision_flags")
    op.drop_table("decisions")
    op.drop_table("summaries")
    op.drop_table("transcripts")
    op.drop_table("meeting_tags")
    op.drop_table("meetings")
    op.drop_table("tags")
    op.drop_table("users")
