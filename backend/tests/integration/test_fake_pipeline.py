from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.analysis import AnalysisResult, AnalysisRun
from app.models.normalized_document import NormalizedDocument
from app.models.raw_document import RawDocument
from app.models.report import Report, ReportVersion
from app.models.task import TaskLog
from app.schemas.task import TaskCreate
from app.services.task_execution_service import TaskExecutionService
from app.services.task_service import TaskService
from app.core.config import settings


def test_fake_pipeline_end_to_end(tmp_path: Path) -> None:
    engine = create_engine(
        "sqlite://",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(engine)

    original_data_root = settings.data_root
    settings.data_root = str(tmp_path / "data")
    try:
        with TestingSessionLocal() as db:
            task_service = TaskService(db)
            task = task_service.create_task(
                TaskCreate(
                    platform="xiaohongshu",
                    keyword="瑞幸咖啡",
                    limit=3,
                    time_range="7d",
                    with_detail=True,
                    auto_report=True,
                )
            )

            execution_service = TaskExecutionService(db)
            executed = execution_service.execute_fake_pipeline(task.id)

            assert executed.status == "success"
            assert executed.current_stage == "done"
            assert executed.progress == 100

            assert db.query(RawDocument).count() == 1
            assert db.query(NormalizedDocument).count() == 3
            assert db.query(AnalysisRun).count() == 1
            assert db.query(AnalysisResult).count() == 4
            assert db.query(Report).count() == 1
            assert db.query(ReportVersion).count() == 1
            assert db.query(TaskLog).count() >= 5

            raw_file = Path(db.query(RawDocument).first().file_path)
            report_version = db.query(ReportVersion).first()
            assert raw_file.exists()
            assert Path(report_version.markdown_path).exists()
            assert Path(report_version.html_path).exists()
    finally:
        settings.data_root = original_data_root
