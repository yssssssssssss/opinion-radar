from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WorkerResult:
    task_id: str
    accepted: bool
    reason: str


class SerialWorker:
    def __init__(self) -> None:
        self.current_task_id: str | None = None

    def can_accept(self) -> bool:
        return self.current_task_id is None

    def claim(self, task_id: str) -> WorkerResult:
        if self.current_task_id is not None:
            return WorkerResult(task_id=task_id, accepted=False, reason="worker_busy")
        self.current_task_id = task_id
        return WorkerResult(task_id=task_id, accepted=True, reason="claimed")

    def release(self, task_id: str) -> WorkerResult:
        if self.current_task_id != task_id:
            return WorkerResult(task_id=task_id, accepted=False, reason="not_owner")
        self.current_task_id = None
        return WorkerResult(task_id=task_id, accepted=True, reason="released")

