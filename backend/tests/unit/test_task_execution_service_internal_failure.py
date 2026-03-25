from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
from app.schemas.task import TaskCreate
from app.services.task_execution_service import TaskExecutionError, TaskExecutionService
from app.services.task_service import TaskService
from app.workers.runtime import serial_worker


class ExplodingAnalyzer:
    def run(self, keyword: str, documents: list[dict]):
        raise RuntimeError("boom")


class StubOpenCLIRunner:
    def run_json(self, args, *, timeout=60):
        return [{"rank": 1, "title": "标题A", "author": "作者A"}]


def test_execute_real_search_pipeline_marks_internal_failure(tmp_path: Path) -> None:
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
                    platform="zhihu",
                    keyword="瑞幸咖啡",
                    limit=1,
                    time_range="7d",
                    with_detail=True,
                    auto_report=True,
                )
            )
            service = TaskExecutionService(
                db,
                opencli_runner=StubOpenCLIRunner(),
                real_analyzer=ExplodingAnalyzer(),
            )
            try:
                service.execute_real_search_pipeline(task.id)
            except TaskExecutionError as exc:
                assert exc.status_code == 500
            else:
                raise AssertionError("Expected TaskExecutionError")

            reloaded = TaskService(db).get_task(task.id)
            assert reloaded is not None
            assert reloaded.status == "failed"
            assert reloaded.error_category == "SYSTEM_FATAL_ERROR"
            assert reloaded.error_message == "boom"
    finally:
        settings.data_root = original_data_root
        serial_worker.current_task_id = None
