import json

from app.llm.custom_responses_client import (
    CustomResponsesConfig,
    CustomResponsesLLMClient,
    CustomResponsesLLMError,
)


class StubHTTPResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_custom_responses_client_parses_output_text() -> None:
    response_payload = {
        "output_text": json.dumps(
            {
                "sentiment": {"positive": 1, "neutral": 0, "negative": 2},
                "topics": [{"name": "服务体验", "count": 2}],
                "risks": [{"level": "high", "label": "扩散风险", "reason": "负面反馈较多"}],
                "summary": "总体负面为主",
            },
            ensure_ascii=False,
        )
    }

    client = CustomResponsesLLMClient(
        config=CustomResponsesConfig(
            provider="custom",
            base_url="https://example.com",
            model="gpt-test",
            reasoning_effort="high",
            disable_response_storage=True,
            api_key="test-key",
        ),
        urlopen=lambda req, timeout=60: StubHTTPResponse(response_payload),
    )
    bundle = client.analyze("瑞幸咖啡", [{"id": "1", "title": "测试标题", "url": "https://example.com"}])
    assert bundle.summary == "总体负面为主"
    assert bundle.model_provider == "custom"
    assert bundle.model_name == "gpt-test"


def test_custom_responses_client_requires_api_key() -> None:
    client = CustomResponsesLLMClient(
        config=CustomResponsesConfig(
            provider="custom",
            base_url="https://example.com",
            model="gpt-test",
            reasoning_effort="high",
            disable_response_storage=True,
            api_key="",
        ),
        urlopen=lambda req, timeout=60: StubHTTPResponse({}),
    )
    try:
        client.analyze("瑞幸咖啡", [])
    except CustomResponsesLLMError as exc:
        assert exc.category == "LLM_CONFIG_MISSING"
    else:
        raise AssertionError("Expected LLM_CONFIG_MISSING")


def test_custom_responses_client_parses_sse_output() -> None:
    sse_payload = "\n".join(
        [
            'event: response.output_text.delta',
            'data: {"type":"response.output_text.delta","delta":"{\\"sentiment\\": {\\"positive\\": 1, \\"neutral\\": 2, \\"negative\\": 3}, \\"topics\\": [{\\"name\\": \\"服务\\", \\"count\\": 2}], \\"risks\\": [{\\"level\\": \\"medium\\", \\"label\\": \\"争议\\", \\"reason\\": \\"标题中有分化反馈\\"}], \\"summary\\": \\"标题级证据显示有争议\\"}"}',
            "",
        ]
    )

    class StubSSEResponse:
        def read(self):
            return sse_payload.encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    client = CustomResponsesLLMClient(
        config=CustomResponsesConfig(
            provider="custom",
            base_url="https://example.com",
            model="gpt-test",
            reasoning_effort="high",
            disable_response_storage=True,
            api_key="test-key",
        ),
        urlopen=lambda req, timeout=60: StubSSEResponse(),
    )

    bundle = client.analyze("瑞幸咖啡", [{"id": "1", "title": "测试标题"}])
    assert bundle.sentiment["negative"] == 3
    assert bundle.summary == "标题级证据显示有争议"


def test_custom_responses_client_strips_markdown_and_coerces_ints() -> None:
    response_payload = {
        "output_text": """```json
{
  "sentiment": {"positive": "1", "neutral": "0", "negative": "2"},
  "topics": [{"name": "服务体验", "count": "2"}],
  "risks": [{"level": "high", "label": "扩散风险", "reason": "负面反馈较多"}],
  "summary": "总体负面为主"
}
```"""
    }

    client = CustomResponsesLLMClient(
        config=CustomResponsesConfig(
            provider="custom",
            base_url="https://example.com",
            model="gpt-test",
            reasoning_effort="high",
            disable_response_storage=True,
            api_key="test-key",
        ),
        urlopen=lambda req, timeout=60: StubHTTPResponse(response_payload),
    )

    bundle = client.analyze("瑞幸咖啡", [{"id": "1", "title": "测试标题"}])
    assert bundle.sentiment["positive"] == 1
    assert bundle.topics[0]["count"] == 2
