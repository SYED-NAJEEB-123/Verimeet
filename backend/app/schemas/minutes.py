from datetime import datetime
from pydantic import BaseModel, Field


class AgendaTopicItem(BaseModel):
    topic: str = Field(min_length=1)
    timestamp: str = "00:00"
    start_seconds: float = Field(ge=0.0, default=0.0)
    discussion_points: list[str] = Field(default_factory=list)


class MinutesDecisionItem(BaseModel):
    statement: str = Field(min_length=1)
    consensus_label: str
    consensus_assessment: str
    consensus_score: float = Field(ge=0.0, le=100.0)


class MinutesActionItem(BaseModel):
    task: str = Field(min_length=1)
    owner: str = "Not mentioned"
    deadline: str = "Not mentioned"
    clarity_score: float = Field(ge=0.0, le=100.0, default=0.0)


class MinutesLLMPayload(BaseModel):
    attendees: list[str] = Field(default_factory=lambda: ["Not mentioned"])
    agenda_topics: list[AgendaTopicItem] = Field(default_factory=list)
    open_issues: list[str] = Field(default_factory=lambda: ["Not mentioned"])
    next_meeting_date: str = "Not mentioned"


class MinutesContent(BaseModel):
    title: str
    date: str = "Not mentioned"
    duration: str = "Not mentioned"
    attendees: list[str] = Field(default_factory=lambda: ["Not mentioned"])
    agenda_topics: list[AgendaTopicItem] = Field(default_factory=list)
    decisions: list[MinutesDecisionItem] = Field(default_factory=list)
    action_items: list[MinutesActionItem] = Field(default_factory=list)
    open_issues: list[str] = Field(default_factory=lambda: ["Not mentioned"])
    next_meeting_date: str = "Not mentioned"


class MinutesOut(BaseModel):
    id: int
    meeting_id: int
    content: MinutesContent
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
