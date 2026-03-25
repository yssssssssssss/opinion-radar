from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.report import TaskReportRead
from app.schemas.snapshot import SnapshotFileRead, TaskSnapshotsRead
from app.schemas.task import TaskCreate, TaskLogRead, TaskRead
from app.services.task_execution_service import TaskExecutionError, TaskExecutionService
from app.services.task_service import TaskService

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _read_optional_text(path: str | None) -> str:
    if not path:
        return ""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _read_required_text(path: str | None) -> str:
    content = _read_optional_text(path)
    if not content:
        raise HTTPException(status_code=404, detail="Snapshot file not found")
    return content


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> TaskRead:
    service = TaskService(db)
    task = service.create_task(payload)
    return TaskRead.model_validate(task)


@router.get("", response_model=list[TaskRead])
def list_tasks(db: Session = Depends(get_db)) -> list[TaskRead]:
    service = TaskService(db)
    return [TaskRead.model_validate(task) for task in service.list_tasks()]


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: str, db: Session = Depends(get_db)) -> TaskRead:
    service = TaskService(db)
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskRead.model_validate(task)


@router.get("/{task_id}/logs", response_model=list[TaskLogRead])
def list_task_logs(task_id: str, db: Session = Depends(get_db)) -> list[TaskLogRead]:
    service = TaskService(db)
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return [TaskLogRead.model_validate(log) for log in service.list_logs(task_id)]


@router.get("/{task_id}/report/latest", response_model=TaskReportRead)
def get_latest_report(task_id: str, db: Session = Depends(get_db)) -> TaskReportRead:
    service = TaskService(db)
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    result = service.get_latest_report_version(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Report not found")

    report, version = result
    markdown = _read_optional_text(version.markdown_path)
    html = _read_optional_text(version.html_path)

    return TaskReportRead(
        report_id=report.id,
        report_version_id=version.id,
        version_no=version.version_no,
        summary=version.summary,
        markdown_path=version.markdown_path,
        html_path=version.html_path,
        markdown=markdown,
        html=html,
        created_at=version.created_at,
    )


@router.get("/{task_id}/report/latest/download")
def download_latest_report(
    task_id: str,
    format: Literal["markdown", "html"] = Query(...),
    db: Session = Depends(get_db),
) -> Response:
    service = TaskService(db)
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    result = service.get_latest_report_version(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Report not found")

    _, version = result
    if format == "markdown":
        content = _read_optional_text(version.markdown_path)
        if not content:
            raise HTTPException(status_code=404, detail="Markdown report not found")
        filename = f"{task_id}-report-v{version.version_no}.md"
        media_type = "text/markdown; charset=utf-8"
    else:
        content = _read_optional_text(version.html_path)
        if not content:
            raise HTTPException(status_code=404, detail="HTML report not found")
        filename = f"{task_id}-report-v{version.version_no}.html"
        media_type = "text/html; charset=utf-8"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{task_id}/snapshots/latest", response_model=TaskSnapshotsRead)
def get_latest_snapshots(task_id: str, db: Session = Depends(get_db)) -> TaskSnapshotsRead:
    service = TaskService(db)
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    raw_document = service.get_latest_raw_document(task_id)
    analysis_snapshot = service.get_latest_analysis_snapshot(task_id)

    raw = None
    if raw_document is not None:
        raw = SnapshotFileRead(
            id=raw_document.id,
            kind="raw",
            file_path=raw_document.file_path,
            content=_read_optional_text(raw_document.file_path),
            created_at=raw_document.created_at,
        )

    analysis = None
    if analysis_snapshot is not None:
        analysis_run, artifact_path = analysis_snapshot
        analysis = SnapshotFileRead(
            id=analysis_run.id,
            kind="analysis",
            file_path=artifact_path,
            content=_read_optional_text(artifact_path),
            created_at=analysis_run.created_at,
        )

    return TaskSnapshotsRead(raw=raw, analysis=analysis)


@router.get("/{task_id}/snapshots/{kind}/latest/download")
def download_latest_snapshot(
    task_id: str,
    kind: Literal["raw", "analysis"],
    db: Session = Depends(get_db),
) -> Response:
    service = TaskService(db)
    task = service.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    if kind == "raw":
        raw_document = service.get_latest_raw_document(task_id)
        if raw_document is None:
            raise HTTPException(status_code=404, detail="Raw snapshot not found")
        path = raw_document.file_path
        snapshot_id = raw_document.id
    else:
        analysis_snapshot = service.get_latest_analysis_snapshot(task_id)
        if analysis_snapshot is None:
            raise HTTPException(status_code=404, detail="Analysis snapshot not found")
        analysis_run, path = analysis_snapshot
        snapshot_id = analysis_run.id

    filename = f"{task_id}-{kind}-{snapshot_id}{Path(path).suffix or '.json'}"
    return Response(
        content=_read_required_text(path),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{task_id}/execute-fake", response_model=TaskRead)
def execute_fake_task(task_id: str, db: Session = Depends(get_db)) -> TaskRead:
    service = TaskExecutionService(db)
    try:
        task = service.execute_fake_pipeline(task_id)
    except TaskExecutionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return TaskRead.model_validate(task)


@router.post("/{task_id}/execute-real", response_model=TaskRead)
def execute_real_task(task_id: str, db: Session = Depends(get_db)) -> TaskRead:
    service = TaskExecutionService(db)
    try:
        task = service.execute_real_search_pipeline(task_id)
    except TaskExecutionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return TaskRead.model_validate(task)
