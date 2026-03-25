from __future__ import annotations

import json

from app.llm.custom_responses_client import CustomResponsesLLMClient, CustomResponsesLLMError


def main() -> int:
    client = CustomResponsesLLMClient()
    try:
        bundle = client.analyze(
            keyword="瑞幸咖啡",
            documents=[
                {
                    "id": "doc_1",
                    "title": "瑞幸咖啡争议上升",
                    "content": None,
                    "url": "https://example.com/1",
                },
                {
                    "id": "doc_2",
                    "title": "瑞幸咖啡评价分化",
                    "content": None,
                    "url": "https://example.com/2",
                },
            ],
        )
    except CustomResponsesLLMError as exc:
        print(
            json.dumps(
                {"ok": False, "category": exc.category, "message": exc.message},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "summary": bundle.summary,
                "sentiment": bundle.sentiment,
                "topics": bundle.topics,
                "risks": bundle.risks,
                "model_provider": bundle.model_provider,
                "model_name": bundle.model_name,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
