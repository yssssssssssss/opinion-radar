from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import Literal


class TaskCreate(BaseModel):
    platform: Literal["xiaohongshu", "weibo", "zhihu", "smzdm"]
    keyword: str
    limit: int = Field(default=50, ge=1, le=200)
    time_range: str = "7d"
    with_detail: bool = True
    auto_report: bool = True


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    platform: str
    keyword: str
    status: str
    current_stage: str
    progress: int
    retry_count: int
    max_retries: int
    error_category: str | None
    error_code: str | None
    error_message: str | None
    cancel_requested: bool
    created_at: datetime
    updated_at: datetime


class TaskQueryParams(BaseModel):
    limit: int
    time_range: str
    with_detail: bool
    auto_report: bool

    def as_json_dict(self) -> dict[str, Any]:
        return self.model_dump()


class TaskLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: str
    stage: str | None
    level: str
    category: str | None
    message: str
    details_json: str | None
    created_at: datetime
