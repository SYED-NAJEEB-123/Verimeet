from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class StanceTag(Base):
    __tablename__ = "stance_tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    decision_id: Mapped[int] = mapped_column(
        ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    segment_index: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(120), nullable=False)
    timestamp_start: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    stance: Mapped[str] = mapped_column(String(24), nullable=False)  # PROPOSE|AGREE|OBJECT|QUESTION|DEFER|NEUTRAL
    hedging_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)

    decision = relationship("Decision", back_populates="stance_tags")


class Objection(Base):
    __tablename__ = "objections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    decision_id: Mapped[int] = mapped_column(
        ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    segment_index: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(120), nullable=False)
    timestamp_start: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    resolution_status: Mapped[str] = mapped_column(
        String(24), default="ignored", nullable=False
    )  # answered | conceded | ignored
    resolved_by_segment_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)

    decision = relationship("Decision", back_populates="objections")
