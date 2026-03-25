from datetime import datetime

from pydantic import BaseModel


class ReportListItemRead(BaseModel):
    report_id: str
    task_id: str
    task_keyword: str
    platform: str
    report_type: str
    version_no: int
    summary: str | None
    markdown_path: str | None
    html_path: str | None
    created_at: datetime
    updated_at: datetime


class TaskReportRead(BaseModel):
    report_id: str
    report_version_id: str
    version_no: int
    summary: str | None
    markdown_path: str | None
    html_path: str | None
    markdown: str
    html: str
    created_at: datetime
