from datetime import datetime, timezone
from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class Series(Base):
    """A recurring meeting series / project / team grouping for commitment tracking."""

    __tablename__ = "series"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    meetings: Mapped[list["Meeting"]] = relationship("Meeting", back_populates="series")
    commitments: Mapped[list["Commitment"]] = relationship(
        "Commitment", back_populates="series", cascade="all, delete-orphan"
    )
