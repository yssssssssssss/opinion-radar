from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AnalysisBundle:
    sentiment: dict
    topics: list[dict]
    risks: list[dict]
    summary: str
    analyzer_version: str
    prompt_version: str
    model_provider: str
    model_name: str
    model_reasoning_effort: str | None

