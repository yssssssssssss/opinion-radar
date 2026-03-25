from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.analyzers.fake_pipeline import FakeAnalysisPipeline
from app.core.config import settings
from app.db.base import Base
from app.models.analysis import AnalysisRun
from app.models.normalized_document import NormalizedDocument
from app.models.raw_document import RawDocument
from app.models.report import ReportVersion
from app.schemas.task import TaskCreate
from app.services.task_execution_service import TaskExecutionService
from app.services.task_service import TaskService
from app.workers.runtime import serial_worker


class StubOpenCLIRunner:
    def run_json(self, args, *, timeout=60):
        assert args[0] == "xiaohongshu"
        assert args[1] == "search"
        return [
            {
                "rank": 1,
                "title": "瑞幸咖啡争议上升",
                "author": "作者A",
                "likes": "88",
                "url": "https://www.xiaohongshu.com/explore/test1",
            },
            {
                "rank": 2,
                "title": "瑞幸咖啡评价分化",
                "author": "作者B",
                "likes": "13",
                "url": "https://www.xiaohongshu.com/explore/test2",
            },
        ]


def test_real_search_pipeline_with_stub_runner(tmp_path: Path) -> None:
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
    serial_worker.current_task_id = None
    try:
        with TestingSessionLocal() as db:
            task = TaskService(db).create_task(
                TaskCreate(
                    platform="xiaohongshu",
                    keyword="瑞幸咖啡",
                    limit=2,
                    time_range="7d",
                    with_detail=True,
                    auto_report=True,
                )
            )
            service = TaskExecutionService(
                db,
                opencli_runner=StubOpenCLIRunner(),
                real_analyzer=FakeAnalysisPipeline(),
            )
            executed = service.execute_real_search_pipeline(task.id)

            assert executed.status == "success"
            assert executed.current_stage == "done"
            assert db.query(RawDocument).count() == 1
            assert db.query(NormalizedDocument).count() == 2
            assert db.query(AnalysisRun).count() == 1
            assert db.query(ReportVersion).count() == 1
            doc = db.query(NormalizedDocument).first()
            assert doc.evidence_level == "title_only"
            assert doc.rank == 1
            assert Path(db.query(ReportVersion).first().markdown_path).exists()
    finally:
        settings.data_root = original_data_root
        serial_worker.current_task_id = None
