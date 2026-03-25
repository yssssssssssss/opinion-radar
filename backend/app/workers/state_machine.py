from __future__ import annotations

from dataclasses import dataclass


TASK_STAGES = ("queued", "collecting", "normalizing", "analyzing", "reporting", "done")
TASK_STATUSES = ("pending", "running", "success", "failed", "canceled")


@dataclass(frozen=True)
class TaskState:
    status: str
    stage: str


class TaskStateMachine:
    def __init__(self, state: TaskState) -> None:
        self._validate(state.status, state.stage)
        self.state = state

    @staticmethod
    def _validate(status: str, stage: str) -> None:
        if status not in TASK_STATUSES:
            raise ValueError(f"Unsupported status: {status}")
        if stage not in TASK_STAGES:
            raise ValueError(f"Unsupported stage: {stage}")

    def start(self) -> TaskState:
        if self.state.status != "pending" or self.state.stage != "queued":
            raise ValueError("Only pending/queued tasks can start")
        return TaskState(status="running", stage="collecting")

    def advance(self) -> TaskState:
        if self.state.status != "running":
            raise ValueError("Only running tasks can advance")
        order = {stage: index for index, stage in enumerate(TASK_STAGES)}
        current_index = order[self.state.stage]
        if self.state.stage in {"reporting", "done"}:
            raise ValueError("Cannot advance from terminal stage")
        next_stage = TASK_STAGES[current_index + 1]
        return TaskState(status="running", stage=next_stage)

    def complete(self) -> TaskState:
        if self.state.status != "running":
            raise ValueError("Only running tasks can complete")
        return TaskState(status="success", stage="done")

    def fail(self) -> TaskState:
        if self.state.status not in {"pending", "running"}:
            raise ValueError("Only pending or running tasks can fail")
        return TaskState(status="failed", stage="done")

    def cancel(self) -> TaskState:
        if self.state.status not in {"pending", "running"}:
            raise ValueError("Only pending or running tasks can cancel")
        return TaskState(status="canceled", stage="done")

