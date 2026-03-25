from __future__ import annotations

from dataclasses import dataclass

from app.models.task import Task


@dataclass
class FakeCollectResult:
    command: list[str]
    records: list[dict]


class FakeCollector:
    def collect(self, task: Task) -> FakeCollectResult:
        records = [
            {
                "post_id": f"{task.platform}_001",
                "title": f"{task.keyword} 讨论升温",
                "content": f"关于 {task.keyword} 的负面反馈开始增加，用户集中抱怨体验问题。",
                "author_name": "用户甲",
                "author_id": "user_a",
                "url": f"https://{task.platform}.example.com/posts/001",
                "publish_time": "2026-03-24T10:00:00+08:00",
                "likes": 120,
                "comments": 16,
                "shares": 8,
                "language": "zh",
                "extra_json": {"source_platform": task.platform},
            },
            {
                "post_id": f"{task.platform}_002",
                "title": f"{task.keyword} 服务争议",
                "content": f"不少用户提到 {task.keyword} 服务响应慢，情绪偏负面。",
                "author_name": "用户乙",
                "author_id": "user_b",
                "url": f"https://{task.platform}.example.com/posts/002",
                "publish_time": "2026-03-24T11:00:00+08:00",
                "likes": 86,
                "comments": 11,
                "shares": 4,
                "language": "zh",
                "extra_json": {"source_platform": task.platform},
            },
            {
                "post_id": f"{task.platform}_003",
                "title": f"{task.keyword} 正向反馈",
                "content": f"也有部分用户认为 {task.keyword} 整体还可以，但担心争议继续扩散。",
                "author_name": "用户丙",
                "author_id": "user_c",
                "url": f"https://{task.platform}.example.com/posts/003",
                "publish_time": "2026-03-24T12:00:00+08:00",
                "likes": 42,
                "comments": 6,
                "shares": 2,
                "language": "zh",
                "extra_json": {"source_platform": task.platform},
            },
        ]
        command = ["fakecli", task.platform, "search", task.keyword, "--limit", "3", "--format", "json"]
        return FakeCollectResult(command=command, records=records)

