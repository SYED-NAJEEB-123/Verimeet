from datetime import datetime
from pydantic import BaseModel


class DriftEventOut(BaseModel):
    flag_id: int
    flag_type: str
    similarity_score: float
    explanation: str
    decision_id: int
    decision_statement: str
    decision_topic: str
    meeting_id: int
    meeting_title: str
    meeting_date: datetime
    consensus_label: str
    consensus_score: float
    prior_decision_id: int | None
    prior_statement: str | None
    prior_meeting_title: str | None
    prior_meeting_date: datetime | None


class TopicTimelineNode(BaseModel):
    decision_id: int
    meeting_id: int
    meeting_title: str
    meeting_date: datetime
    statement: str
    consensus_label: str
    consensus_score: float
    flag_type: str | None = None
    explanation: str | None = None


class TopicTimelineOut(BaseModel):
    topic: str
    nodes: list[TopicTimelineNode]
