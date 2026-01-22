from pydantic import BaseModel, Field
from typing import Any, Dict, Optional

class EnqueueRequest(BaseModel):
    task_name: str = Field(..., description="send_email | process_image | data_crunch")
    payload: Dict[str, Any] = Field(default_factory=dict)
    delay_seconds: Optional[int] = Field(None, ge=0, description="Optional delay before execution")

class EnqueueResponse(BaseModel):
    task_id: str
    status_url: str
    result_url: str

class TaskStatus(BaseModel):
    task_id: str
    state: str
    info: Any | None = None
