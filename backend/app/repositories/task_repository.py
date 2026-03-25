from sqlalchemy.orm import Session

from app.models.task import Task, TaskLog


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, task: Task) -> Task:
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get(self, task_id: str) -> Task | None:
        return self.db.get(Task, task_id)

    def list_tasks(self) -> list[Task]:
        return self.db.query(Task).order_by(Task.created_at.desc()).all()

    def save(self, task: Task) -> Task:
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def add_log(self, log: TaskLog) -> TaskLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def list_logs(self, task_id: str) -> list[TaskLog]:
        return (
            self.db.query(TaskLog)
            .filter(TaskLog.task_id == task_id)
            .order_by(TaskLog.created_at.asc(), TaskLog.id.asc())
            .all()
        )
