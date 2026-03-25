from __future__ import annotations

import json
import os

from app.db.session import SessionLocal
from app.models.report import Report, ReportVersion
from app.schemas.task import TaskCreate
from app.main import _ensure_local_runtime_ready
from app.services.task_execution_service import TaskExecutionError, TaskExecutionService
from app.services.task_service import TaskService
from app.workers.runtime import serial_worker


def main() -> int:
    _ensure_local_runtime_ready()
    serial_worker.current_task_id = None

    platform = os.getenv("OPINION_RADAR_PLATFORM", "xiaohongshu")
    keyword = os.getenv("OPINION_RADAR_KEYWORD", "瑞幸咖啡")
    limit = int(os.getenv("OPINION_RADAR_LIMIT", "5"))

    with SessionLocal() as db:
        task = TaskService(db).create_task(
            TaskCreate(
                platform=platform,
                keyword=keyword,
                limit=limit,
                time_range="7d",
                with_detail=True,
                auto_report=True,
            )
        )

        try:
            executed = TaskExecutionService(db).execute_real_search_pipeline(task.id)
        except TaskExecutionError as exc:
            refreshed = TaskService(db).get_task(task.id)
            print(
                json.dumps(
                    {
                        "ok": False,
                        "task_id": task.id,
                        "status_code": exc.status_code,
                        "message": exc.message,
                        "task_status": refreshed.status if refreshed else None,
                        "error_category": refreshed.error_category if refreshed else None,
                        "error_message": refreshed.error_message if refreshed else None,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 1

        version = (
            db.query(ReportVersion)
            .join(Report, Report.id == ReportVersion.report_id)
            .filter(Report.task_id == executed.id)
            .order_by(ReportVersion.created_at.desc())
            .first()
        )
        print(
            json.dumps(
                {
                    "ok": True,
                    "task_id": executed.id,
                    "status": executed.status,
                    "stage": executed.current_stage,
                    "progress": executed.progress,
                    "report_markdown_path": version.markdown_path if version else None,
                    "report_html_path": version.html_path if version else None,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
