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


def test_reports_api_lists_latest_reports(tmp_path: Path) -> None:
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
                    "platform": "weibo",
                    "keyword": "瑞幸咖啡",
                    "limit": 3,
                    "time_range": "7d",
                    "with_detail": True,
                    "auto_report": True,
                },
            )
            task_id = create_response.json()["id"]
            assert client.post(f"/api/tasks/{task_id}/execute-fake").status_code == 200

            reports_response = client.get("/api/reports")
            assert reports_response.status_code == 200
            payload = reports_response.json()
            assert len(payload) == 1
            assert payload[0]["task_id"] == task_id
            assert payload[0]["platform"] == "weibo"
            assert payload[0]["report_id"].startswith("report_")
    finally:
        app.dependency_overrides.clear()
        settings.data_root = original_data_root
        serial_worker.current_task_id = None
