from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from app.schemas.commitment_tracker import CommitmentOut


class TranscriptSegmentOut(BaseModel):
    id: int
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str

    model_config = {"from_attributes": True}


class StanceTagOut(BaseModel):
    id: int
    segment_index: int
    speaker: str
    timestamp_start: float
    quote: str
    stance: str
    hedging_score: float
    rationale: str

    model_config = {"from_attributes": True}


class ObjectionOut(BaseModel):
    id: int
    segment_index: int
    speaker: str
    timestamp_start: float
    quote: str
    resolution_status: str
    resolved_by_segment_index: int | None
    explanation: str

    model_config = {"from_attributes": True}


class DecisionFlagOut(BaseModel):
    id: int
    decision_id: int
    prior_decision_id: int | None
    flag_type: str
    similarity_score: float
    explanation: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DecisionOut(BaseModel):
    id: int
    meeting_id: int
    topic: str
    statement: str
    source_quote: str
    speaker: str | None
    segment_index: int
    timestamp_start: float
    timestamp_end: float
    evidence_span: dict[str, Any] | None
    grounding_score: float
    possible_hallucination: bool
    consensus_label: str
    consensus_score: float
    consensus_breakdown: dict[str, Any] | None
    review_status: str
    stance_tags: list[StanceTagOut] = Field(default_factory=list)
    objections: list[ObjectionOut] = Field(default_factory=list)
    flags: list[DecisionFlagOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ActionItemOut(BaseModel):
    id: int
    meeting_id: int
    task_text: str
    owner: str | None
    due_date_text: str | None
    source_quote: str
    speaker: str | None
    segment_index: int
    timestamp_start: float
    timestamp_end: float
    evidence_span: dict[str, Any] | None
    grounding_score: float
    possible_hallucination: bool
    commitment_type: str
    confidence: float
    needs_clarification: bool
    commitment_signals: dict[str, Any] | None
    is_zombie: bool
    occurrence_count: int
    review_status: str

    model_config = {"from_attributes": True}


class SummaryOut(BaseModel):
    overview: str
    key_topics: list[str]
    talk_time_share: dict[str, float]

    model_config = {"from_attributes": True}


class MeetingStatusOut(BaseModel):
    id: int
    title: str
    status: str
    progress: int
    status_message: str
    error_message: str | None = None


class MeetingListItemOut(BaseModel):
    id: int
    title: str
    meeting_date: datetime
    source_type: str
    duration_seconds: float
    status: str
    progress: int
    series_id: int | None = None
    tags: list[str] = Field(default_factory=list)
    decision_count: int = 0
    action_item_count: int = 0
    avg_consensus_score: float = 0.0
    false_consensus_count: int = 0


class MeetingReviewOut(BaseModel):
    id: int
    title: str
    meeting_date: datetime
    source_type: str
    audio_url: str | None
    duration_seconds: float
    status: str
    progress: int
    status_message: str
    series_id: int | None = None
    tags: list[str] = Field(default_factory=list)
    summary: SummaryOut | None = None
    segments: list[TranscriptSegmentOut] = Field(default_factory=list)
    decisions: list[DecisionOut] = Field(default_factory=list)
    action_items: list[ActionItemOut] = Field(default_factory=list)
    commitments: list[CommitmentOut] = Field(default_factory=list)


class DecisionReviewUpdate(BaseModel):
    statement: str | None = None
    topic: str | None = None
    review_status: str = Field(pattern="^(pending|confirmed|rejected)$")


class ActionItemConfirmIn(BaseModel):
    action: str = Field(pattern="^(confirm|reject|edit)$")
    task_text: str | None = None
    owner: str | None = None
    due_date: str | None = None
    priority: str = Field(default="Medium", pattern="^(Low|Medium|High|Critical)$")
    assignee_id: int | None = None
