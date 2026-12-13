from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.types import EmbeddingVector


class ActionItem(Base):
    __tablename__ = "action_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_text: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str | None] = mapped_column(String(120), nullable=True)
    due_date_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_quote: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(120), nullable=True)
    segment_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    timestamp_start: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    timestamp_end: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_span: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Grounding (Feature A)
    grounding_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    possible_hallucination: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Commitment Strength (Feature B)
    commitment_type: Mapped[str] = mapped_column(
        String(32), default="SOFT", nullable=False
    )  # FIRM | SOFT | ASSIGNED-BY-OTHERS
    confidence: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    needs_clarification: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    commitment_signals: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Zombie tracking (Feature D)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(64), nullable=True)
    is_zombie: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Review state: pending | confirmed | rejected
    review_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    meeting = relationship("Meeting", back_populates="action_items")
    task = relationship("Task", back_populates="action_item", uselist=False)
