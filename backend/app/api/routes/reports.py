from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.report import ReportListItemRead
from app.services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("", response_model=list[ReportListItemRead])
def list_reports(db: Session = Depends(get_db)) -> list[ReportListItemRead]:
    service = ReportService(db)
    rows = service.list_latest_reports()
    return [
        ReportListItemRead(
            report_id=report.id,
            task_id=task.id,
            task_keyword=task.keyword,
            platform=task.platform,
            report_type=report.report_type,
            version_no=version.version_no,
            summary=version.summary,
            markdown_path=version.markdown_path,
            html_path=version.html_path,
            created_at=version.created_at,
            updated_at=report.updated_at,
        )
        for report, version, task in rows
    ]
