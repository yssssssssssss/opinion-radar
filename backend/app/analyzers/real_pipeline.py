from __future__ import annotations

from app.analyzers.types import AnalysisBundle
from app.llm.custom_responses_client import CustomResponsesLLMClient


class RealAnalysisPipeline:
    def __init__(self, llm_client: CustomResponsesLLMClient | None = None) -> None:
        self.llm_client = llm_client or CustomResponsesLLMClient()

    def run(self, keyword: str, documents: list[dict]) -> AnalysisBundle:
        return self.llm_client.analyze(keyword=keyword, documents=documents)

