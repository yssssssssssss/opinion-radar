from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.collectors.opencli_runner import OpenCLICommandResult, OpenCLIRunner
from app.core.config import settings


@dataclass
class CapabilitySnapshot:
    opencli_list: OpenCLICommandResult
    opencli_doctor: OpenCLICommandResult
    platform_help: dict[str, OpenCLICommandResult]
    search_help: dict[str, OpenCLICommandResult]


class CapabilityAuditService:
    def __init__(self, runner: OpenCLIRunner | None = None) -> None:
        self.runner = runner or OpenCLIRunner()

    def snapshot(self, platforms: list[str]) -> CapabilitySnapshot:
        opencli_list = self.runner.run(["list"], timeout=30)
        opencli_doctor = self.runner.run(["doctor"], timeout=30)
        platform_help: dict[str, OpenCLICommandResult] = {}
        search_help: dict[str, OpenCLICommandResult] = {}
        for platform in platforms:
            platform_help[platform] = self.runner.run([platform, "--help"], timeout=30)
            search_help[platform] = self.runner.run([platform, "search", "--help"], timeout=30)
        return CapabilitySnapshot(
            opencli_list=opencli_list,
            opencli_doctor=opencli_doctor,
            platform_help=platform_help,
            search_help=search_help,
        )

    def snapshot_and_persist(self, platforms: list[str]) -> Path:
        snapshot = self.snapshot(platforms)
        return self.persist_snapshot(snapshot)

    def persist_snapshot(self, snapshot: CapabilitySnapshot) -> Path:
        now = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = Path(settings.data_root) / "analysis" / "capability-audit"
        path.mkdir(parents=True, exist_ok=True)
        file_path = path / f"opencli-capability-{now}.json"
        payload = {
            "created_at": now,
            "opencli_list": self._serialize(snapshot.opencli_list),
            "opencli_doctor": self._serialize(snapshot.opencli_doctor),
            "platform_help": {key: self._serialize(value) for key, value in snapshot.platform_help.items()},
            "search_help": {key: self._serialize(value) for key, value in snapshot.search_help.items()},
        }
        file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return file_path

    @staticmethod
    def _serialize(result: OpenCLICommandResult) -> dict:
        return {
            "command": result.command,
            "exit_code": result.exit_code,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
