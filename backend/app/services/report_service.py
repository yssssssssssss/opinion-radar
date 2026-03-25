from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.report import Report, ReportVersion
from app.models.task import Task


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_latest_reports(self) -> list[tuple[Report, ReportVersion, Task]]:
        rows = (
            self.db.query(Report, ReportVersion, Task)
            .join(ReportVersion, Report.current_version_id == ReportVersion.id)
            .join(Task, Task.id == Report.task_id)
            .order_by(Report.updated_at.desc(), Report.created_at.desc())
            .all()
        )
        return [(report, version, task) for report, version, task in rows]
