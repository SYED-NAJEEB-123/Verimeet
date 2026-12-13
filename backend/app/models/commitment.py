from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class Commitment(Base):
    """Structured commitment extracted from a meeting and tracked across a series."""

    __tablename__ = "commitments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    series_id: Mapped[int | None] = mapped_column(
        ForeignKey("series.id", ondelete="SET NULL"), nullable=True, index=True
    )
    decision_id: Mapped[int | None] = mapped_column(
        ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Extracted fields
    task: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    deadline: Mapped[str | None] = mapped_column(String(120), nullable=True)
    deliverable: Mapped[str] = mapped_column(Text, nullable=False)
    source_timestamp: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    source_quote: Mapped[str] = mapped_column(Text, nullable=False)
    segment_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Clarity scoring (0-100: rule-based + LLM)
    clarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    clarity_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_vague: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    vague_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_rewrite: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Cross-meeting follow-through state: Open | Done | Discussed | Dropped | Silently Ignored
    status: Mapped[str] = mapped_column(String(32), default="Open", nullable=False, index=True)
    evidence_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_timestamp: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_meeting_id: Mapped[int | None] = mapped_column(
        ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    followup_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Semantic embedding for cross-meeting matching
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    meeting = relationship("Meeting", foreign_keys=[meeting_id], back_populates="commitments")
    evidence_meeting = relationship("Meeting", foreign_keys=[evidence_meeting_id])
    series = relationship("Series", back_populates="commitments")
    decision = relationship("Decision")
