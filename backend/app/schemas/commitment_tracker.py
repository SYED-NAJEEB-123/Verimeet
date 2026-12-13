from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


CommitmentStatus = Literal["Open", "Done", "Discussed", "Dropped", "Silently Ignored"]


class ExtractedCommitmentItem(BaseModel):
    task: str = Field(min_length=3)
    owner: str | None = None
    deadline: str | None = None
    deliverable: str = Field(min_length=2)
    source_timestamp: float = Field(ge=0.0)
    source_quote: str = Field(min_length=3)
    segment_index: int = Field(ge=0, default=0)


class CommitmentExtractionPayload(BaseModel):
    commitments: list[ExtractedCommitmentItem] = Field(default_factory=list)


class CommitmentClarityLLMResult(BaseModel):
    specificity_score: float = Field(ge=0.0, le=30.0)
    is_vague: bool
    reason: str | None = None
    suggested_rewrite: str | None = None


class FollowupVerifyLLMResult(BaseModel):
    status: Literal["Done", "Discussed", "Dropped", "Silently Ignored"]
    evidence_segment_index: int | None = None
    evidence_snippet: str = ""
    rationale: str = ""


class SeriesCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = ""


class SeriesOut(BaseModel):
    id: int
    name: str
    description: str
    created_at: datetime
    meeting_count: int = 0
    commitment_count: int = 0
    follow_through_rate: float = 0.0

    model_config = {"from_attributes": True}


class CommitmentOut(BaseModel):
    id: int
    meeting_id: int
    meeting_title: str | None = None
    series_id: int | None
    decision_id: int | None
    task: str
    owner: str | None
    deadline: str | None
    deliverable: str
    source_timestamp: float
    source_quote: str
    segment_index: int
    clarity_score: float
    clarity_breakdown: dict[str, Any] | None
    is_vague: bool
    vague_reason: str | None
    suggested_rewrite: str | None
    status: str
    evidence_snippet: str | None
    evidence_timestamp: float | None
    evidence_meeting_id: int | None
    evidence_meeting_title: str | None = None
    similarity_score: float | None
    followup_rationale: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DecisionFollowThroughOut(BaseModel):
    decision_id: int
    meeting_id: int
    meeting_title: str
    topic: str
    statement: str
    consensus_label: str
    consensus_score: float
    agreement_was_real: bool
    followed_through_status: str
    linked_commitments: list[CommitmentOut] = Field(default_factory=list)


class SeriesCommitmentsResponse(BaseModel):
    series: SeriesOut
    follow_through_rate: float
    status_counts: dict[str, int]
    commitments: list[CommitmentOut]
    decisions_with_followthrough: list[DecisionFollowThroughOut]


class FollowupCheckResultItem(BaseModel):
    commitment_id: int
    task: str
    previous_status: str
    new_status: str
    similarity_score: float
    evidence_snippet: str | None
    evidence_timestamp: float | None
    rationale: str


class FollowupCheckResponse(BaseModel):
    meeting_id: int
    series_id: int
    checked_count: int
    updated_count: int
    results: list[FollowupCheckResultItem]
