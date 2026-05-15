import uuid
from datetime import datetime
from pydantic import BaseModel


class TaskRead(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    agent_name: str
    status: str
    request_text: str
    trace_id: str | None
    response_text: str | None
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None

    model_config = {"from_attributes": True}
