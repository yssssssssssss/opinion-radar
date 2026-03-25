from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.capability_audit_service import CapabilityAuditService


class StubAuditService:
    def snapshot(self, platforms):
        result = type(
            "Result",
            (),
            {
                "command": ["opencli", "doctor"],
                "exit_code": 0,
                "stdout": "doctor ok",
                "stderr": "",
            },
        )()
        return type(
            "Snapshot",
            (),
            {
                "opencli_list": result,
                "opencli_doctor": result,
                "platform_help": {platform: result for platform in platforms},
                "search_help": {platform: result for platform in platforms},
            },
        )()

    def persist_snapshot(self, snapshot):
        path = Path(settings.data_root) / "analysis" / "capability-audit"
        path.mkdir(parents=True, exist_ok=True)
        file_path = path / "stub.json"
        file_path.write_text("{}", encoding="utf-8")
        return file_path


def test_system_api_snapshot_and_doctor(tmp_path: Path, monkeypatch) -> None:
    original_data_root = settings.data_root
    settings.data_root = str(tmp_path / "data")
    monkeypatch.setattr("app.api.routes.system.CapabilityAuditService", lambda: StubAuditService())
    try:
        client = TestClient(app)
        doctor_response = client.get("/api/system/opencli/doctor")
        assert doctor_response.status_code == 200
        assert doctor_response.json()["stdout"] == "doctor ok"

        snapshot_response = client.post("/api/system/opencli/capability-snapshot")
        assert snapshot_response.status_code == 200
        assert snapshot_response.json()["file_path"].endswith("stub.json")
    finally:
        settings.data_root = original_data_root

