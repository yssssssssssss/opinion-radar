from __future__ import annotations

from dataclasses import dataclass

from app.collectors.opencli_runner import (
    OpenCLICommandFailedError,
    OpenCLIJSONDecodeError,
    OpenCLINotFoundError,
    OpenCLIRunner,
    OpenCLITimeoutError,
)
from app.models.task import Task


class OpenCLICollectorError(Exception):
    def __init__(self, category: str, message: str) -> None:
        self.category = category
        self.message = message
        super().__init__(message)


@dataclass
class OpenCLICollectResult:
    command: list[str]
    payload: list[dict]


class BaseOpenCLICollector:
    platform: str
    search_argument_name: str

    def __init__(self, runner: OpenCLIRunner | None = None) -> None:
        self.runner = runner or OpenCLIRunner()

    def build_search_command(self, keyword: str, *, limit: int) -> list[str]:
        return [
            self.platform,
            "search",
            keyword,
            "--limit",
            str(limit),
            "-f",
            "json",
        ]

    def collect_search(self, task: Task, *, limit: int) -> OpenCLICollectResult:
        command = self.build_search_command(task.keyword, limit=limit)
        try:
            payload = self.runner.run_json(command, timeout=120)
        except OpenCLINotFoundError as exc:
            raise OpenCLICollectorError("COLLECTOR_CMD_NOT_FOUND", str(exc)) from exc
        except OpenCLITimeoutError as exc:
            raise OpenCLICollectorError("OPENCLI_DAEMON_START_TIMEOUT", str(exc)) from exc
        except OpenCLIJSONDecodeError as exc:
            raise OpenCLICollectorError("OPENCLI_OUTPUT_SCHEMA_MISMATCH", str(exc)) from exc
        except OpenCLICommandFailedError as exc:
            category = self._classify_command_failure(exc.result.stderr or exc.result.stdout)
            raise OpenCLICollectorError(category, exc.args[0]) from exc
        records = self._extract_records(payload)
        normalized = [self._map_record(index, record) for index, record in enumerate(records)]
        return OpenCLICollectResult(command=command, payload=normalized)

    def _extract_records(self, payload) -> list[dict]:
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("items", "results", "data", "list"):
                value = payload.get(key)
                if isinstance(value, list):
                    return value
            return [payload]
        raise OpenCLICollectorError("OPENCLI_OUTPUT_SCHEMA_MISMATCH", "Unsupported payload type from opencli")

    def _classify_command_failure(self, text: str) -> str:
        lowered = text.lower()
        if "failed to start opencli daemon" in lowered or "daemon" in lowered:
            return "OPENCLI_DAEMON_START_TIMEOUT"
        if "cookie" in lowered:
            return "OPENCLI_COOKIE_REQUIRED"
        if "browser" in lowered:
            return "OPENCLI_BROWSER_REQUIRED"
        return "COLLECTOR_CMD_FAILED"

    def _map_record(self, index: int, record: dict) -> dict:
        raise NotImplementedError

    @staticmethod
    def _to_int(value):
        if value is None:
            return None
        if isinstance(value, int):
            return value
        text = str(value).strip()
        digits = "".join(ch for ch in text if ch.isdigit())
        return int(digits) if digits else None

    @staticmethod
    def _normalize_url(url: str | None) -> str | None:
        if not url:
            return None
        if url.startswith("//"):
            return f"https:{url}"
        return url


class OpenCliXiaohongshuCollector(BaseOpenCLICollector):
    platform = "xiaohongshu"
    search_argument_name = "query"

    def _map_record(self, index: int, record: dict) -> dict:
        return {
            "rank": record.get("rank", index + 1),
            "title": record.get("title"),
            "content": None,
            "author_name": record.get("author"),
            "author_id": None,
            "url": self._normalize_url(record.get("url")),
            "publish_time": None,
            "likes": self._to_int(record.get("likes")),
            "comments": None,
            "shares": None,
            "language": "zh",
            "evidence_level": "title_only",
            "extra_json": record,
        }


class OpenCliWeiboCollector(BaseOpenCLICollector):
    platform = "weibo"
    search_argument_name = "keyword"

    def _map_record(self, index: int, record: dict) -> dict:
        return {
            "rank": record.get("rank", index + 1),
            "title": record.get("title"),
            "content": None,
            "author_name": record.get("author"),
            "author_id": None,
            "url": self._normalize_url(record.get("url")),
            "publish_time": record.get("time"),
            "likes": None,
            "comments": None,
            "shares": None,
            "language": "zh",
            "evidence_level": "title_only",
            "extra_json": record,
        }


class OpenCliZhihuCollector(BaseOpenCLICollector):
    platform = "zhihu"
    search_argument_name = "query"

    def _map_record(self, index: int, record: dict) -> dict:
        return {
            "rank": record.get("rank", index + 1),
            "title": record.get("title"),
            "content": None,
            "author_name": record.get("author"),
            "author_id": None,
            "url": self._normalize_url(record.get("url")),
            "publish_time": None,
            "likes": self._to_int(record.get("votes")),
            "comments": None,
            "shares": None,
            "language": "zh",
            "evidence_level": "title_only",
            "extra_json": record,
        }


class OpenCliSmzdmCollector(BaseOpenCLICollector):
    platform = "smzdm"
    search_argument_name = "query"

    def _map_record(self, index: int, record: dict) -> dict:
        return {
            "rank": record.get("rank", index + 1),
            "title": record.get("title"),
            "content": None,
            "author_name": record.get("mall"),
            "author_id": None,
            "url": self._normalize_url(record.get("url")),
            "publish_time": None,
            "likes": None,
            "comments": self._to_int(record.get("comments")),
            "shares": None,
            "language": "zh",
            "evidence_level": "title_only",
            "extra_json": record,
        }
