from __future__ import annotations

import json
import uuid
from datetime import datetime, UTC

from sqlalchemy.orm import Session

from app.models.analysis import AnalysisResult, AnalysisRun
from app.models.report import Report, ReportVersion
from app.models.raw_document import RawDocument
from app.models.task import Task
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreate, TaskQueryParams


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TaskRepository(db)

    def create_task(self, payload: TaskCreate) -> Task:
        now = datetime.now(UTC)
        query = TaskQueryParams(
            limit=payload.limit,
            time_range=payload.time_range,
            with_detail=payload.with_detail,
            auto_report=payload.auto_report,
        )
        task = Task(
            id=f"task_{uuid.uuid4().hex[:12]}",
            platform=payload.platform,
            keyword=payload.keyword,
            query_params_json=json.dumps(query.as_json_dict(), ensure_ascii=False),
            status="pending",
            current_stage="queued",
            progress=0,
            retry_count=0,
            max_retries=2,
            error_category=None,
            error_code=None,
            error_message=None,
            collector_exit_code=None,
            cancel_requested=False,
            started_at=None,
            finished_at=None,
            created_at=now,
            updated_at=now,
        )
        return self.repo.add(task)

    def get_task(self, task_id: str) -> Task | None:
        return self.repo.get(task_id)

    def list_tasks(self) -> list[Task]:
        return self.repo.list_tasks()

    def list_logs(self, task_id: str):
        return self.repo.list_logs(task_id)

    def get_latest_report_version(self, task_id: str) -> tuple[Report, ReportVersion] | None:
        row = (
            self.db.query(Report, ReportVersion)
            .join(ReportVersion, Report.current_version_id == ReportVersion.id)
            .filter(Report.task_id == task_id)
            .order_by(Report.updated_at.desc())
            .first()
        )
        if row is None:
            return None
        report, version = row
        return report, version

    def get_latest_raw_document(self, task_id: str) -> RawDocument | None:
        return (
            self.db.query(RawDocument)
            .filter(RawDocument.task_id == task_id)
            .order_by(RawDocument.created_at.desc())
            .first()
        )

    def get_latest_analysis_snapshot(self, task_id: str) -> tuple[AnalysisRun, str] | None:
        analysis_run = (
            self.db.query(AnalysisRun)
            .filter(AnalysisRun.task_id == task_id)
            .order_by(AnalysisRun.created_at.desc())
            .first()
        )
        if analysis_run is None:
            return None

        summary_result = (
            self.db.query(AnalysisResult)
            .filter(
                AnalysisResult.analysis_run_id == analysis_run.id,
                AnalysisResult.result_type == "summary",
            )
            .order_by(AnalysisResult.created_at.desc())
            .first()
        )
        if summary_result is None:
            return None

        try:
            payload = json.loads(summary_result.result_json)
        except json.JSONDecodeError:
            return None
        artifact_path = payload.get("artifact_path")
        if not isinstance(artifact_path, str) or not artifact_path:
            return None
        return analysis_run, artifact_path
