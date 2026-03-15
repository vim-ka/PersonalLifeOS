from datetime import datetime

from pydantic import BaseModel


class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    status: str = "open"
    priority: str = "medium"
    deadline: datetime | None = None
    account_id: int | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    priority: str | None = None
    deadline: datetime | None = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    status: str
    priority: str
    deadline: datetime | None
    source_email_id: int | None
    account_id: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskFromEmailResponse(BaseModel):
    task: TaskResponse
    ai_hints: "TaskHints"


class TaskHints(BaseModel):
    suggested_title: str
    suggested_priority: str = "medium"
    suggested_deadline: datetime | None = None
    confidence: float = 0.0
