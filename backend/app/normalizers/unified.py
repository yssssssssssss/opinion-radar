from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass
class NormalizedRecord:
    source_index: int
    rank: int
    dedupe_key: str
    content_hash: str
    post_id: str | None
    title: str | None
    content: str | None
    author_name: str | None
    author_id: str | None
    url: str | None
    publish_time: datetime | None
    likes: int | None
    comments: int | None
    shares: int | None
    language: str | None
    evidence_level: str
    extra_json: dict


class UnifiedNormalizer:
    def normalize(self, records: list[dict]) -> list[NormalizedRecord]:
        deduped: list[NormalizedRecord] = []
        seen: set[str] = set()
        for index, record in enumerate(records):
            title = record.get("title")
            content = record.get("content")
            fingerprint_source = content or title or json.dumps(record, ensure_ascii=False, sort_keys=True)
            content_hash = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()
            post_id = record.get("post_id")
            url = record.get("url")
            dedupe_key = post_id or url or title or content_hash
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            publish_time = self._parse_datetime(record.get("publish_time"))
            deduped.append(
                NormalizedRecord(
                    source_index=index,
                    rank=self._parse_rank(record.get("rank"), index),
                    dedupe_key=dedupe_key,
                    content_hash=content_hash,
                    post_id=post_id,
                    title=title,
                    content=content,
                    author_name=record.get("author_name"),
                    author_id=record.get("author_id"),
                    url=url,
                    publish_time=publish_time,
                    likes=record.get("likes"),
                    comments=record.get("comments"),
                    shares=record.get("shares"),
                    language=record.get("language"),
                    evidence_level=record.get("evidence_level") or "title_only",
                    extra_json=record.get("extra_json") or {},
                )
            )
        return deduped

    @staticmethod
    def _parse_datetime(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value).astimezone(UTC).replace(tzinfo=None)
        except ValueError:
            return None

    @staticmethod
    def _parse_rank(value, index: int) -> int:
        try:
            if value is None:
                return index + 1
            return int(value)
        except (TypeError, ValueError):
            return index + 1
