from typing import Literal
from pydantic import BaseModel, Field, field_validator


class ExtractedDecision(BaseModel):
    topic: str = Field(min_length=2, max_length=200)
    statement: str = Field(min_length=5)
    source_quote: str = Field(min_length=3)
    speaker: str | None = None
    segment_index: int = Field(ge=0)
    timestamp_start: float = Field(ge=0.0)
    timestamp_end: float = Field(ge=0.0)

    @field_validator("timestamp_end")
    @classmethod
    def check_timestamps(cls, v: float, info) -> float:
        start = info.data.get("timestamp_start", 0.0)
        return max(v, start)


class ExtractedActionItem(BaseModel):
    task: str = Field(min_length=3)
    owner: str | None = None
    due_date: str | None = None
    source_quote: str = Field(min_length=3)
    speaker: str | None = None
    segment_index: int = Field(ge=0)
    timestamp_start: float = Field(ge=0.0)
    timestamp_end: float = Field(ge=0.0)

    @field_validator("timestamp_end")
    @classmethod
    def check_timestamps(cls, v: float, info) -> float:
        start = info.data.get("timestamp_start", 0.0)
        return max(v, start)


class ExtractionPayload(BaseModel):
    summary: str = Field(min_length=10)
    key_topics: list[str] = Field(min_length=1, max_length=12)
    decisions: list[ExtractedDecision] = Field(default_factory=list)
    action_items: list[ExtractedActionItem] = Field(default_factory=list)


StanceLabel = Literal["PROPOSE", "AGREE", "OBJECT", "QUESTION", "DEFER", "NEUTRAL"]
ResolutionStatus = Literal["answered", "conceded", "ignored"]
ConsensusLabel = Literal["EXPLICIT", "IMPLICIT", "CONTESTED", "FALSE_CONSENSUS"]


class StanceItem(BaseModel):
    segment_index: int = Field(ge=0)
    speaker: str = Field(min_length=1)
    stance: StanceLabel
    hedging_score: float = Field(ge=0.0, le=1.0, default=0.0)
    rationale: str = ""


class StanceTaggingPayload(BaseModel):
    stances: list[StanceItem] = Field(default_factory=list)


class ResolutionItem(BaseModel):
    objection_segment_index: int = Field(ge=0)
    resolution_status: ResolutionStatus
    resolved_by_segment_index: int | None = None
    explanation: str = ""


class ObjectionResolutionPayload(BaseModel):
    resolutions: list[ResolutionItem] = Field(default_factory=list)


class SinglePromptConsensusPayload(BaseModel):
    consensus_label: ConsensusLabel
    consensus_score: float = Field(ge=0.0, le=100.0)
    rationale: str = ""


class DriftExplanationPayload(BaseModel):
    explanation: str = Field(min_length=5)
