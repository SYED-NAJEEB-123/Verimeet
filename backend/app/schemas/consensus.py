from typing import Any
from pydantic import BaseModel
from app.schemas.meeting import ObjectionOut, StanceTagOut


class ConsensusBreakdown(BaseModel):
    distinct_agreeing_speakers: int
    total_speakers_in_window: int
    resolved_objections: int
    unresolved_objections: int
    participation_coverage: float
    avg_hedging: float
    ablation_disabled: list[str] = []


class DecisionConsensusOut(BaseModel):
    decision_id: int
    meeting_id: int
    meeting_title: str | None = None
    topic: str
    statement: str
    source_quote: str
    timestamp_start: float
    consensus_label: str
    consensus_score: float
    breakdown: dict[str, Any]
    stance_tags: list[StanceTagOut]
    objections: list[ObjectionOut]
    unresolved_objections: list[ObjectionOut]


class DemoAuditRequest(BaseModel):
    transcript: str
    method: str = "verimeet_full"


class DemoAuditResponse(BaseModel):
    summary: str
    key_topics: list[str]
    decisions: list[dict[str, Any]]
    action_items: list[dict[str, Any]]
    method_used: str
    latency_ms: int
