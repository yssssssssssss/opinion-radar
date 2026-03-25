import json
from pathlib import Path

from app.core.config import settings
from app.services.capability_audit_service import CapabilityAuditService


def test_capability_audit_reads_local_help() -> None:
    service = CapabilityAuditService()
    command_list = service.runner.run(["list"], timeout=10)
    xhs_help = service.runner.run(["xiaohongshu", "--help"], timeout=10)
    weibo_search_help = service.runner.run(["weibo", "search", "--help"], timeout=10)
    assert command_list.exit_code == 0
    assert "available commands" in command_list.stdout
    assert "xiaohongshu commands" in xhs_help.stdout
    assert "搜索微博" in weibo_search_help.stdout


class StubRunner:
    def run(self, args, *, timeout=30):
        return type(
            "Result",
            (),
            {
                "command": ["opencli", *args],
                "exit_code": 0,
                "stdout": f"stdout for {' '.join(args)}",
                "stderr": "",
            },
        )()


def test_capability_snapshot_persist(tmp_path: Path) -> None:
    service = CapabilityAuditService(runner=StubRunner())
    original_data_root = settings.data_root
    settings.data_root = str(tmp_path / "data")
    try:
        snapshot = service.snapshot(["xiaohongshu"])
        path = service.persist_snapshot(snapshot)
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert path.exists()
        assert "opencli_list" in payload
        assert payload["platform_help"]["xiaohongshu"]["stdout"] == "stdout for xiaohongshu --help"
    finally:
        settings.data_root = original_data_root
