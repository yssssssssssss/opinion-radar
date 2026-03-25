from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FakeLLMResponse:
    sentiment: dict
    topics: list[dict]
    risks: list[dict]
    summary: str


class FakeLLMClient:
    provider = "fake"
    model = "fake-gpt"
    reasoning_effort = "none"

    def analyze(self, keyword: str, documents: list[dict]) -> FakeLLMResponse:
        total = len(documents)
        return FakeLLMResponse(
            sentiment={"positive": 1, "neutral": 0, "negative": max(total - 1, 1)},
            topics=[
                {"name": "服务体验", "count": max(total - 1, 1)},
                {"name": "争议扩散", "count": 1},
            ],
            risks=[
                {
                    "level": "high",
                    "label": "负面舆情扩散风险",
                    "reason": f"{keyword} 相关讨论中负面反馈占比偏高，且存在传播迹象。",
                }
            ],
            summary=f"{keyword} 当前舆情以负面讨论为主，主要集中在服务体验和争议扩散风险。",
        )

