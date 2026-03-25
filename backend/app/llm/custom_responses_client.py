from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib import request
from urllib.error import HTTPError, URLError

from app.analyzers.types import AnalysisBundle
from app.core.config import settings


class CustomResponsesLLMError(Exception):
    def __init__(self, category: str, message: str) -> None:
        self.category = category
        self.message = message
        super().__init__(message)


@dataclass
class CustomResponsesConfig:
    provider: str
    base_url: str
    model: str
    reasoning_effort: str | None
    disable_response_storage: bool
    api_key: str

    @classmethod
    def from_settings(cls) -> "CustomResponsesConfig":
        return cls(
            provider=settings.opinion_radar_llm_provider,
            base_url=settings.opinion_radar_llm_base_url.rstrip("/"),
            model=settings.opinion_radar_llm_model,
            reasoning_effort=settings.opinion_radar_llm_reasoning_effort,
            disable_response_storage=settings.opinion_radar_llm_disable_response_storage,
            api_key=settings.opinion_radar_llm_api_key,
        )


class CustomResponsesLLMClient:
    USER_AGENT = "curl/8.7.1"

    def __init__(
        self,
        config: CustomResponsesConfig | None = None,
        *,
        urlopen=request.urlopen,
    ) -> None:
        self.config = config or CustomResponsesConfig.from_settings()
        self._urlopen = urlopen

    def analyze(self, keyword: str, documents: list[dict]) -> AnalysisBundle:
        if not self.config.api_key:
            raise CustomResponsesLLMError("LLM_CONFIG_MISSING", "Missing OPINION_RADAR_LLM_API_KEY")

        payload = self._build_payload(keyword, documents)
        req = request.Request(
            url=f"{self.config.base_url}/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "text/event-stream, application/json",
                "User-Agent": self.USER_AGENT,
                "Authorization": f"Bearer {self.config.api_key}",
            },
            method="POST",
        )
        try:
            with self._urlopen(req, timeout=60) as response:
                raw = response.read().decode("utf-8")
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore") if exc.fp else str(exc)
            raise CustomResponsesLLMError("LLM_REQUEST_ERROR", detail) from exc
        except URLError as exc:
            raise CustomResponsesLLMError("LLM_REQUEST_ERROR", str(exc)) from exc
        except TimeoutError as exc:
            raise CustomResponsesLLMError("LLM_TIMEOUT", str(exc)) from exc

        try:
            text = self._extract_text(raw)
        except CustomResponsesLLMError:
            raise
        except Exception as exc:
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", str(exc)) from exc
        try:
            parsed = self._coerce_output(json.loads(self._normalize_json_text(text)))
        except json.JSONDecodeError as exc:
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "LLM output_text is not valid JSON") from exc

        return AnalysisBundle(
            sentiment=parsed["sentiment"],
            topics=parsed["topics"],
            risks=parsed["risks"],
            summary=parsed["summary"],
            analyzer_version="custom-responses-v1",
            prompt_version="risk-search-v1",
            model_provider=self.config.provider,
            model_name=self.config.model,
            model_reasoning_effort=self.config.reasoning_effort,
        )

    def _build_payload(self, keyword: str, documents: list[dict]) -> dict:
        evidence = [
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "content": item.get("content"),
                "url": item.get("url"),
            }
            for item in documents
        ]
        return {
            "model": self.config.model,
            "store": not self.config.disable_response_storage,
            "input": [
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "你是舆情风控分析助手。你只能基于给定的搜索结果证据工作。"
                                "如果证据主要是标题和链接，就按标题级证据分析，不要臆造正文。"
                                "请只输出一个 JSON 对象，不要输出 markdown，不要输出代码块，不要解释。"
                                "JSON 必须包含四个字段：sentiment、topics、risks、summary。"
                                "其中 sentiment 是 {positive, neutral, negative} 三个整数。"
                                "topics 是数组，每项包含 name 和 count。"
                                "risks 是数组，每项包含 level、label、reason；level 只能是 low、medium、high。"
                            ),
                        }
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": json.dumps(
                                {
                                    "keyword": keyword,
                                    "evidence_level": "title_only",
                                    "documents": evidence,
                                },
                                ensure_ascii=False,
                            ),
                        }
                    ],
                },
            ],
        }

    @staticmethod
    def _extract_text(raw: str) -> str:
        stripped = raw.strip()
        if not stripped:
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "Empty LLM response body")

        if stripped.startswith("{"):
            response_json = json.loads(stripped)
            return CustomResponsesLLMClient._extract_text_from_response_json(response_json)

        if "event:" in stripped and "data:" in stripped:
            return CustomResponsesLLMClient._extract_text_from_sse(stripped)

        return stripped

    @staticmethod
    def _extract_text_from_response_json(response_json: dict[str, Any]) -> str:
        if isinstance(response_json.get("error"), dict):
            message = response_json["error"].get("message") or json.dumps(response_json["error"], ensure_ascii=False)
            raise CustomResponsesLLMError("LLM_REQUEST_ERROR", str(message))

        if isinstance(response_json.get("output_text"), str) and response_json["output_text"].strip():
            return response_json["output_text"]

        for item in response_json.get("output", []):
            for content in item.get("content", []):
                text = content.get("text")
                if content.get("type") in {"output_text", "text"} and isinstance(text, str) and text.strip():
                    return text
                if isinstance(content.get("value"), str) and content["value"].strip():
                    return content["value"]

        raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "Cannot extract output_text from JSON response")

    @staticmethod
    def _extract_text_from_sse(raw: str) -> str:
        deltas: list[str] = []
        done_text: str | None = None
        completed_text: str | None = None
        for line in raw.splitlines():
            if not line.startswith("data: "):
                continue
            payload = line[6:].strip()
            if not payload or payload == "[DONE]":
                continue
            try:
                event = json.loads(payload)
            except json.JSONDecodeError:
                continue
            event_type = event.get("type")
            if event_type == "response.output_text.delta":
                delta = event.get("delta")
                if isinstance(delta, str):
                    deltas.append(delta)
            elif event_type == "response.output_text.done":
                text = event.get("text")
                if isinstance(text, str):
                    done_text = text
            elif event_type in {"response.failed", "error"}:
                error = event.get("error") or {}
                message = error.get("message") or json.dumps(event, ensure_ascii=False)
                raise CustomResponsesLLMError("LLM_REQUEST_ERROR", str(message))
            elif event_type == "response.completed":
                response = event.get("response", {})
                try:
                    completed_text = CustomResponsesLLMClient._extract_text_from_response_json(response)
                except CustomResponsesLLMError:
                    completed_text = completed_text
        if completed_text:
            return completed_text
        if done_text:
            return done_text
        if deltas:
            return "".join(deltas)
        raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "Cannot extract output_text from SSE response")

    @staticmethod
    def _normalize_json_text(text: str) -> str:
        stripped = text.strip()
        if stripped.startswith("```"):
            lines = [line for line in stripped.splitlines() if not line.strip().startswith("```")]
            stripped = "\n".join(lines).strip()
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start != -1 and end != -1 and end > start:
            return stripped[start : end + 1]
        return stripped

    @staticmethod
    def _coerce_output(parsed: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(parsed, dict):
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "LLM output root must be an object")

        required = {"sentiment", "topics", "risks", "summary"}
        if not required.issubset(parsed.keys()):
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "Missing required fields in LLM output")

        sentiment = parsed["sentiment"]
        if not isinstance(sentiment, dict):
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "sentiment must be an object")
        normalized_sentiment = {}
        for key in ("positive", "neutral", "negative"):
            try:
                normalized_sentiment[key] = int(sentiment[key])
            except (KeyError, TypeError, ValueError) as exc:
                raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", f"sentiment.{key} must be an integer") from exc

        topics = parsed["topics"]
        if not isinstance(topics, list):
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "topics must be an array")
        normalized_topics: list[dict[str, Any]] = []
        for item in topics:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "each topic must contain string name")
            try:
                count = int(item.get("count"))
            except (TypeError, ValueError) as exc:
                raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "each topic must contain integer count") from exc
            normalized_topics.append({"name": item["name"], "count": count})

        risks = parsed["risks"]
        if not isinstance(risks, list):
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "risks must be an array")
        normalized_risks: list[dict[str, str]] = []
        for item in risks:
            if not isinstance(item, dict):
                raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "each risk must be an object")
            level = item.get("level")
            label = item.get("label")
            reason = item.get("reason")
            if level not in {"low", "medium", "high"}:
                raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "risk.level must be low/medium/high")
            if not isinstance(label, str) or not isinstance(reason, str):
                raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "risk.label and risk.reason must be strings")
            normalized_risks.append({"level": level, "label": label, "reason": reason})

        summary = parsed["summary"]
        if not isinstance(summary, str) or not summary.strip():
            raise CustomResponsesLLMError("ANALYSIS_OUTPUT_INVALID", "summary must be a non-empty string")

        return {
            "sentiment": normalized_sentiment,
            "topics": normalized_topics,
            "risks": normalized_risks,
            "summary": summary.strip(),
        }
