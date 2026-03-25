from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.config import settings
from app.db.base import Base
from app.main import app
from app.workers.runtime import serial_worker


def test_task_snapshots_api_returns_latest_raw_and_analysis(tmp_path: Path) -> None:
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

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            create_response = client.post(
                "/api/tasks",
                json={
                    "platform": "xiaohongshu",
                    "keyword": "瑞幸咖啡",
                    "limit": 3,
                    "time_range": "7d",
                    "with_detail": True,
                    "auto_report": True,
                },
            )
            task_id = create_response.json()["id"]
            assert client.post(f"/api/tasks/{task_id}/execute-fake").status_code == 200

            snapshots_response = client.get(f"/api/tasks/{task_id}/snapshots/latest")
            assert snapshots_response.status_code == 200
            payload = snapshots_response.json()
            assert payload["raw"]["kind"] == "raw"
            assert "records" in payload["raw"]["content"]
            assert payload["analysis"]["kind"] == "analysis"
            assert "summary" in payload["analysis"]["content"]

            raw_download = client.get(f"/api/tasks/{task_id}/snapshots/raw/latest/download")
            analysis_download = client.get(f"/api/tasks/{task_id}/snapshots/analysis/latest/download")
            assert raw_download.status_code == 200
            assert analysis_download.status_code == 200
            assert "attachment;" in raw_download.headers["content-disposition"]
            assert "attachment;" in analysis_download.headers["content-disposition"]
    finally:
        app.dependency_overrides.clear()
        settings.data_root = original_data_root
        serial_worker.current_task_id = None
