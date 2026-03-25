from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.analyzers.fake_pipeline import FakeAnalysisPipeline
from app.analyzers.real_pipeline import RealAnalysisPipeline
from app.collectors.fake_collector import FakeCollector
from app.collectors.opencli_collectors import (
    OpenCLICollectorError,
    OpenCliSmzdmCollector,
    OpenCliWeiboCollector,
    OpenCliXiaohongshuCollector,
    OpenCliZhihuCollector,
)
from app.collectors.opencli_runner import OpenCLIRunner
from app.core.config import settings
from app.llm.custom_responses_client import CustomResponsesLLMClient, CustomResponsesLLMError
from app.models.analysis import AnalysisResult, AnalysisRun
from app.models.normalized_document import NormalizedDocument
from app.models.raw_document import RawDocument
from app.models.report import Report, ReportVersion
from app.models.task import Task, TaskLog
from app.normalizers.unified import UnifiedNormalizer
from app.reports.report_renderer import ReportRenderer
from app.repositories.task_repository import TaskRepository
from app.workers.runtime import serial_worker
from app.workers.state_machine import TaskState, TaskStateMachine


class TaskExecutionError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class TaskExecutionService:
    def __init__(
        self,
        db: Session,
        opencli_runner: OpenCLIRunner | None = None,
        *,
        fake_analyzer: FakeAnalysisPipeline | None = None,
        real_analyzer: RealAnalysisPipeline | None = None,
    ) -> None:
        self.db = db
        self.repo = TaskRepository(db)
        self.collector = FakeCollector()
        self.opencli_runner = opencli_runner or OpenCLIRunner()
        self.opencli_collectors = {
            "xiaohongshu": OpenCliXiaohongshuCollector(self.opencli_runner),
            "weibo": OpenCliWeiboCollector(self.opencli_runner),
            "zhihu": OpenCliZhihuCollector(self.opencli_runner),
            "smzdm": OpenCliSmzdmCollector(self.opencli_runner),
        }
        self.normalizer = UnifiedNormalizer()
        self.fake_analyzer = fake_analyzer or FakeAnalysisPipeline()
        self.real_analyzer = real_analyzer or RealAnalysisPipeline(CustomResponsesLLMClient())
        self.renderer = ReportRenderer()

    def execute_fake_pipeline(self, task_id: str) -> Task:
        task = self.repo.get(task_id)
        if task is None:
            raise TaskExecutionError("Task not found", status_code=404)
        if task.status != "pending":
            raise TaskExecutionError("Only pending tasks can execute fake pipeline", status_code=409)

        claim = serial_worker.claim(task.id)
        if not claim.accepted:
            raise TaskExecutionError("Serial worker is busy", status_code=409)

        try:
            return self._run(task)
        except TaskExecutionError:
            raise
        except Exception as exc:
            self._guard_internal_failure(task, exc)
            raise TaskExecutionError(str(exc), status_code=500) from exc
        finally:
            serial_worker.release(task.id)

    def execute_real_search_pipeline(self, task_id: str) -> Task:
        task = self.repo.get(task_id)
        if task is None:
            raise TaskExecutionError("Task not found", status_code=404)
        if task.status != "pending":
            raise TaskExecutionError("Only pending tasks can execute real pipeline", status_code=409)

        claim = serial_worker.claim(task.id)
        if not claim.accepted:
            raise TaskExecutionError("Serial worker is busy", status_code=409)

        try:
            return self._run_real_search(task)
        except TaskExecutionError:
            raise
        except Exception as exc:
            self._guard_internal_failure(task, exc)
            raise TaskExecutionError(str(exc), status_code=500) from exc
        finally:
            serial_worker.release(task.id)

    def _run(self, task: Task) -> Task:
        self._transition(task, TaskStateMachine(TaskState(task.status, task.current_stage)).start(), progress=10)
        self._log(task, "INFO", "TASK_EXEC", "Fake pipeline started")

        collected = self.collector.collect(task)
        raw_document = self._persist_raw(task, collected.command, collected.records)
        self._log(task, "INFO", "COLLECT", f"Collected {len(collected.records)} fake records")

        self._transition(task, TaskState(status="running", stage="normalizing"), progress=40)
        normalized_records = self.normalizer.normalize(collected.records)
        normalized_documents = self._persist_normalized(task, raw_document.id, normalized_records)
        self._log(task, "INFO", "NORMALIZE", f"Normalized {len(normalized_documents)} records")

        self._transition(task, TaskState(status="running", stage="analyzing"), progress=70)
        document_dicts = [self._document_to_payload(doc) for doc in normalized_documents]
        analysis = self.fake_analyzer.run(task.keyword, document_dicts)
        analysis_run = self._persist_analysis(task, analysis, normalized_documents)
        self._log(task, "INFO", "ANALYZE", "Fake analysis completed")

        self._transition(task, TaskState(status="running", stage="reporting"), progress=90)
        report = self._persist_report(task, analysis_run.id, analysis, normalized_documents)
        self._log(task, "INFO", "REPORT", f"Report generated: {report.id}")

        final_state = TaskStateMachine(TaskState(status="running", stage="reporting")).complete()
        self._transition(task, final_state, progress=100, finished=True)
        self._log(task, "INFO", "TASK_EXEC", "Fake pipeline finished successfully")
        return task

    def _run_real_search(self, task: Task) -> Task:
        self._transition(task, TaskStateMachine(TaskState(task.status, task.current_stage)).start(), progress=10)
        self._log(task, "INFO", "TASK_EXEC", "Real search pipeline started")

        collector = self.opencli_collectors.get(task.platform)
        if collector is None:
            self._fail_task(task, "COMMAND_UNSUPPORTED", f"Unsupported platform: {task.platform}")
            raise TaskExecutionError(f"Unsupported platform: {task.platform}", status_code=400)

        try:
            collected = collector.collect_search(task, limit=self._task_limit(task))
        except OpenCLICollectorError as exc:
            self._fail_task(task, exc.category, exc.message)
            raise TaskExecutionError(exc.message, status_code=502) from exc

        raw_document = self._persist_raw(task, collected.command, collected.payload)
        self._log(task, "INFO", "COLLECT", f"Collected {len(collected.payload)} opencli records")

        self._transition(task, TaskState(status="running", stage="normalizing"), progress=40)
        normalized_records = self.normalizer.normalize(collected.payload)
        normalized_documents = self._persist_normalized(task, raw_document.id, normalized_records)
        self._log(task, "INFO", "NORMALIZE", f"Normalized {len(normalized_documents)} records")

        self._transition(task, TaskState(status="running", stage="analyzing"), progress=70)
        document_dicts = [self._document_to_payload(doc) for doc in normalized_documents]
        try:
            analysis = self.real_analyzer.run(task.keyword, document_dicts)
        except CustomResponsesLLMError as exc:
            self._fail_task(task, exc.category, exc.message)
            raise TaskExecutionError(exc.message, status_code=502) from exc
        analysis_run = self._persist_analysis(task, analysis, normalized_documents)
        self._log(task, "INFO", "ANALYZE", "Real LLM analysis completed on search-result evidence")

        self._transition(task, TaskState(status="running", stage="reporting"), progress=90)
        report = self._persist_report(task, analysis_run.id, analysis, normalized_documents)
        self._log(task, "INFO", "REPORT", f"Report generated: {report.id}")

        final_state = TaskStateMachine(TaskState(status="running", stage="reporting")).complete()
        self._transition(task, final_state, progress=100, finished=True)
        self._log(task, "INFO", "TASK_EXEC", "Real search pipeline finished successfully")
        return task

    def _persist_raw(self, task: Task, command: list[str], records: list[dict]) -> RawDocument:
        now = self._now()
        raw_id = f"raw_{uuid.uuid4().hex[:12]}"
        file_path = self._artifact_path("raw", task.id, f"{raw_id}.json")
        payload = {"command": command, "records": records}
        file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        raw_document = RawDocument(
            id=raw_id,
            task_id=task.id,
            platform=task.platform,
            keyword=task.keyword,
            file_path=str(file_path),
            file_hash=self._sha256_text(json.dumps(payload, ensure_ascii=False)),
            record_count=len(records),
            command_json=json.dumps(command, ensure_ascii=False),
            stderr_path=None,
            created_at=now,
        )
        self.db.add(raw_document)
        self.db.commit()
        self.db.refresh(raw_document)
        return raw_document

    def _persist_normalized(self, task: Task, raw_document_id: str, normalized_records: list) -> list[NormalizedDocument]:
        now = self._now()
        documents: list[NormalizedDocument] = []
        for record in normalized_records:
            document = NormalizedDocument(
                id=f"doc_{uuid.uuid4().hex[:12]}",
                task_id=task.id,
                raw_document_id=raw_document_id,
                platform=task.platform,
                keyword=task.keyword,
                source_index=record.source_index,
                dedupe_key=record.dedupe_key,
                content_hash=record.content_hash,
                post_id=record.post_id,
                title=record.title,
                content=record.content,
                author_name=record.author_name,
                author_id=record.author_id,
                url=record.url,
                publish_time=record.publish_time,
                rank=record.rank,
                evidence_level=record.evidence_level,
                likes=record.likes,
                comments=record.comments,
                shares=record.shares,
                language=record.language,
                extra_json=json.dumps(record.extra_json, ensure_ascii=False),
                created_at=now,
                updated_at=now,
            )
            self.db.add(document)
            documents.append(document)
        self.db.commit()
        for document in documents:
            self.db.refresh(document)
        return documents

    def _persist_analysis(self, task: Task, analysis, normalized_documents: list[NormalizedDocument]) -> AnalysisRun:
        now = self._now()
        analysis_run = AnalysisRun(
            id=f"analysis_{uuid.uuid4().hex[:12]}",
            task_id=task.id,
            analysis_type="search_risk_analysis",
            status="success",
            input_document_count=len(normalized_documents),
            analyzer_version=analysis.analyzer_version,
            prompt_version=analysis.prompt_version,
            model_provider=analysis.model_provider,
            model_name=analysis.model_name,
            model_reasoning_effort=analysis.model_reasoning_effort,
            config_json=json.dumps(
                {
                    "mode": "search_result_analysis",
                    "evidence_level": self._evidence_level(normalized_documents),
                },
                ensure_ascii=False,
            ),
            started_at=now,
            finished_at=now,
            created_at=now,
        )
        self.db.add(analysis_run)
        self.db.commit()
        self.db.refresh(analysis_run)

        analysis_file = self._artifact_path("analysis", task.id, f"{analysis_run.id}.json")
        analysis_payload = {
            "summary": analysis.summary,
            "sentiment": analysis.sentiment,
            "topics": analysis.topics,
            "risks": analysis.risks,
            "evidence_document_ids": [document.id for document in normalized_documents],
        }
        analysis_file.write_text(json.dumps(analysis_payload, ensure_ascii=False, indent=2), encoding="utf-8")

        for result_type, payload in {
            "sentiment": analysis.sentiment,
            "topics": analysis.topics,
            "risks": analysis.risks,
            "summary": {"text": analysis.summary, "artifact_path": str(analysis_file)},
        }.items():
            result = AnalysisResult(
                id=f"ar_{uuid.uuid4().hex[:12]}",
                analysis_run_id=analysis_run.id,
                result_type=result_type,
                result_json=json.dumps(payload, ensure_ascii=False),
                evidence_document_ids_json=json.dumps([document.id for document in normalized_documents], ensure_ascii=False),
                created_at=now,
            )
            self.db.add(result)
        self.db.commit()
        return analysis_run

    def _persist_report(self, task: Task, analysis_run_id: str, analysis, normalized_documents: list[NormalizedDocument]) -> Report:
        now = self._now()
        report = Report(
            id=f"report_{uuid.uuid4().hex[:12]}",
            task_id=task.id,
            title=f"{task.keyword} 舆情报告",
            report_type="pr-risk",
            current_version_id=None,
            latest_version_no=0,
            created_at=now,
            updated_at=now,
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)

        rendered = self.renderer.render(
            task_id=task.id,
            platform=task.platform,
            keyword=task.keyword,
            analysis=analysis,
            evidence_urls=[document.url for document in normalized_documents if document.url],
            evidence_level=self._evidence_level(normalized_documents),
        )
        markdown_path = self._artifact_path("reports", task.id, f"{report.id}.md")
        html_path = self._artifact_path("reports", task.id, f"{report.id}.html")
        markdown_path.write_text(rendered.markdown, encoding="utf-8")
        html_path.write_text(rendered.html, encoding="utf-8")

        version = ReportVersion(
            id=f"rv_{uuid.uuid4().hex[:12]}",
            report_id=report.id,
            analysis_run_id=analysis_run_id,
            version_no=1,
            summary=analysis.summary,
            source_snapshot_json=json.dumps({"task_id": task.id, "document_count": len(normalized_documents)}, ensure_ascii=False),
            markdown_path=str(markdown_path),
            html_path=str(html_path),
            created_at=now,
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)

        report.current_version_id = version.id
        report.latest_version_no = 1
        report.updated_at = now
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

    def _transition(self, task: Task, state: TaskState, *, progress: int, finished: bool = False) -> None:
        now = self._now()
        task.status = state.status
        task.current_stage = state.stage
        task.progress = progress
        if task.started_at is None:
            task.started_at = now
        if finished:
            task.finished_at = now
        task.updated_at = now
        self.repo.save(task)

    def _fail_task(self, task: Task, category: str, message: str) -> None:
        failed_state = TaskStateMachine(TaskState(status=task.status, stage=task.current_stage)).fail()
        task.error_category = category
        task.error_message = message
        self._transition(task, failed_state, progress=task.progress, finished=True)
        self._log(task, "ERROR", category, message)

    def _log(self, task: Task, level: str, category: str, message: str, details: dict | None = None) -> None:
        log = TaskLog(
            task_id=task.id,
            stage=task.current_stage,
            level=level,
            category=category,
            message=message,
            details_json=json.dumps(details, ensure_ascii=False) if details else None,
            created_at=self._now(),
        )
        self.repo.add_log(log)

    @staticmethod
    def _document_to_payload(document: NormalizedDocument) -> dict:
        return {
            "id": document.id,
            "title": document.title,
            "content": document.content,
            "url": document.url,
            "post_id": document.post_id,
        }

    @staticmethod
    def _sha256_text(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(UTC).replace(tzinfo=None)

    def _artifact_path(self, bucket: str, task_id: str, filename: str) -> Path:
        root = Path(settings.data_root)
        directory = root / bucket / task_id
        directory.mkdir(parents=True, exist_ok=True)
        return directory / filename

    def _guard_internal_failure(self, task: Task, exc: Exception) -> None:
        if task.status == "failed":
            return
        self._fail_task(task, self._classify_internal_failure(task.current_stage), str(exc))

    @staticmethod
    def _task_limit(task: Task) -> int:
        try:
            payload = json.loads(task.query_params_json)
        except json.JSONDecodeError:
            return 20
        value = payload.get("limit", 20)
        return int(value)

    @staticmethod
    def _evidence_level(normalized_documents: list[NormalizedDocument]) -> str:
        if not normalized_documents:
            return "title_only"
        levels = {document.evidence_level or "title_only" for document in normalized_documents}
        return sorted(levels)[0]

    @staticmethod
    def _classify_internal_failure(stage: str | None) -> str:
        mapping = {
            "normalizing": "NORMALIZATION_DATA_ERROR",
            "reporting": "REPORT_RENDER_ERROR",
        }
        return mapping.get(stage or "", "SYSTEM_FATAL_ERROR")
