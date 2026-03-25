from __future__ import annotations

from dataclasses import dataclass

from app.analyzers.types import AnalysisBundle


@dataclass
class RenderedReport:
    markdown: str
    html: str


class ReportRenderer:
    def render(
        self,
        *,
        task_id: str,
        platform: str,
        keyword: str,
        analysis: AnalysisBundle,
        evidence_urls: list[str],
        evidence_level: str,
    ) -> RenderedReport:
        markdown = "\n".join(
            [
                f"# 舆情报告：{keyword}",
                "",
                f"- 任务 ID：{task_id}",
                f"- 平台：{platform}",
                f"- 证据级别：{evidence_level}",
                "",
                "## 执行摘要",
                analysis.summary,
                "",
                "## 情感分布",
                f"- 正面：{analysis.sentiment['positive']}",
                f"- 中性：{analysis.sentiment['neutral']}",
                f"- 负面：{analysis.sentiment['negative']}",
                "",
                "## 热点主题",
                *[f"- {topic['name']}（{topic['count']}）" for topic in analysis.topics],
                "",
                "## 风险点",
                *[f"- [{risk['level']}] {risk['label']}：{risk['reason']}" for risk in analysis.risks],
                "",
                "## 原始来源链接",
                *[f"- {url}" for url in evidence_urls],
            ]
        )
        html = (
            "<html><body>"
            f"<h1>舆情报告：{keyword}</h1>"
            f"<p>任务 ID：{task_id}</p>"
            f"<p>平台：{platform}</p>"
            f"<p>证据级别：{evidence_level}</p>"
            f"<h2>执行摘要</h2><p>{analysis.summary}</p>"
            "<h2>原始来源链接</h2><ul>"
            + "".join(f"<li>{url}</li>" for url in evidence_urls)
            + "</ul></body></html>"
        )
        return RenderedReport(markdown=markdown, html=html)
