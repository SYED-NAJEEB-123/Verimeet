from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.types import EmbeddingVector


class Decision(Base):
    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    source_quote: Mapped[str] = mapped_column(Text, nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(120), nullable=True)
    segment_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    timestamp_start: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    timestamp_end: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_span: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Grounding (Feature A)
    grounding_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    possible_hallucination: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Consensus Integrity (Feature F)
    consensus_label: Mapped[str] = mapped_column(String(32), default="IMPLICIT", nullable=False, index=True)
    consensus_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    consensus_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Drift / Cross-meeting memory (Feature C)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(64), nullable=True)

    # Review state
    review_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    meeting = relationship("Meeting", back_populates="decisions")
    stance_tags: Mapped[list["StanceTag"]] = relationship(
        "StanceTag", back_populates="decision", cascade="all, delete-orphan", lazy="selectin"
    )
    objections: Mapped[list["Objection"]] = relationship(
        "Objection", back_populates="decision", cascade="all, delete-orphan", lazy="selectin"
    )
    flags: Mapped[list["DecisionFlag"]] = relationship(
        "DecisionFlag",
        foreign_keys="DecisionFlag.decision_id",
        back_populates="decision",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class DecisionFlag(Base):
    __tablename__ = "decision_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    decision_id: Mapped[int] = mapped_column(
        ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prior_decision_id: Mapped[int | None] = mapped_column(
        ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True
    )
    flag_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # REVERSAL | REPEAT | DRIFT
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    decision = relationship("Decision", foreign_keys=[decision_id], back_populates="flags")
    prior_decision = relationship("Decision", foreign_keys=[prior_decision_id])
