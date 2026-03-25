import pytest

from app.workers.state_machine import TaskState, TaskStateMachine


def test_start_from_pending_queued() -> None:
    machine = TaskStateMachine(TaskState(status="pending", stage="queued"))
    next_state = machine.start()
    assert next_state.status == "running"
    assert next_state.stage == "collecting"


def test_advance_from_collecting_to_normalizing() -> None:
    machine = TaskStateMachine(TaskState(status="running", stage="collecting"))
    next_state = machine.advance()
    assert next_state.stage == "normalizing"


def test_complete_from_running() -> None:
    machine = TaskStateMachine(TaskState(status="running", stage="reporting"))
    next_state = machine.complete()
    assert next_state.status == "success"
    assert next_state.stage == "done"


def test_invalid_start_raises() -> None:
    machine = TaskStateMachine(TaskState(status="running", stage="collecting"))
    with pytest.raises(ValueError):
        machine.start()

