from datetime import datetime

from pydantic import BaseModel


class SnapshotFileRead(BaseModel):
    id: str
    kind: str
    file_path: str
    content: str
    created_at: datetime


class TaskSnapshotsRead(BaseModel):
    raw: SnapshotFileRead | None
    analysis: SnapshotFileRead | None
