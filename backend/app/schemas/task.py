from datetime import datetime
from pydantic import BaseModel, Field


class TaskCreateIn(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = ""
    owner_name: str | None = None
    assignee_id: int | None = None
    status: str = Field(default="Todo", pattern="^(Todo|In Progress|Done|Blocked)$")
    priority: str = Field(default="Medium", pattern="^(Low|Medium|High|Critical)$")
    due_date: str | None = None
    meeting_id: int | None = None


class TaskUpdateIn(BaseModel):
    title: str | None = None
    description: str | None = None
    owner_name: str | None = None
    assignee_id: int | None = None
    status: str | None = Field(default=None, pattern="^(Todo|In Progress|Done|Blocked)$")
    priority: str | None = Field(default=None, pattern="^(Low|Medium|High|Critical)$")
    due_date: str | None = None
    completed_on_time: bool | None = None


class TaskOut(BaseModel):
    id: int
    action_item_id: int | None
    meeting_id: int | None
    assignee_id: int | None
    owner_name: str | None
    title: str
    description: str
    status: str
    priority: str
    due_date: str | None
    is_zombie: bool
    occurrence_count: int
    commitment_type: str
    commitment_confidence: float
    completed_on_time: bool | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
