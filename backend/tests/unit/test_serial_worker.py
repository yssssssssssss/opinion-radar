from app.workers.serial_worker import SerialWorker


def test_worker_claim_and_release() -> None:
    worker = SerialWorker()
    claimed = worker.claim("task-001")
    assert claimed.accepted is True
    assert worker.can_accept() is False

    released = worker.release("task-001")
    assert released.accepted is True
    assert worker.can_accept() is True


def test_worker_rejects_second_task() -> None:
    worker = SerialWorker()
    worker.claim("task-001")
    second = worker.claim("task-002")
    assert second.accepted is False
    assert second.reason == "worker_busy"

