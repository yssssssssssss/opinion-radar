from __future__ import annotations

from app.analyzers.types import AnalysisBundle
from app.llm.fake_client import FakeLLMClient


class FakeAnalysisPipeline:
    def __init__(self, llm_client: FakeLLMClient | None = None) -> None:
        self.llm_client = llm_client or FakeLLMClient()

    def run(self, keyword: str, documents: list[dict]) -> AnalysisBundle:
        response = self.llm_client.analyze(keyword=keyword, documents=documents)
        return AnalysisBundle(
            sentiment=response.sentiment,
            topics=response.topics,
            risks=response.risks,
            summary=response.summary,
            analyzer_version="fake-v1",
            prompt_version="fake-prompt-v1",
            model_provider=self.llm_client.provider,
            model_name=self.llm_client.model,
            model_reasoning_effort=self.llm_client.reasoning_effort,
        )
