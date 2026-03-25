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


def test_task_report_api_returns_latest_report(tmp_path: Path) -> None:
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
        client = TestClient(app)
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
        assert create_response.status_code == 201
        task_id = create_response.json()["id"]

        execute_response = client.post(f"/api/tasks/{task_id}/execute-fake")
        assert execute_response.status_code == 200

        report_response = client.get(f"/api/tasks/{task_id}/report/latest")
        assert report_response.status_code == 200
        payload = report_response.json()
        assert payload["report_id"].startswith("report_")
        assert "舆情报告" in payload["markdown"]
        assert "<html>" in payload["html"]

        markdown_download = client.get(f"/api/tasks/{task_id}/report/latest/download?format=markdown")
        assert markdown_download.status_code == 200
        assert "attachment;" in markdown_download.headers["content-disposition"]
        assert "舆情报告" in markdown_download.text

        html_download = client.get(f"/api/tasks/{task_id}/report/latest/download?format=html")
        assert html_download.status_code == 200
        assert "attachment;" in html_download.headers["content-disposition"]
        assert "<html>" in html_download.text
    finally:
        app.dependency_overrides.clear()
        settings.data_root = original_data_root
        serial_worker.current_task_id = None
