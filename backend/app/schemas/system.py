from pydantic import BaseModel


class OpenCLIDoctorRead(BaseModel):
    command: list[str]
    exit_code: int
    stdout: str
    stderr: str


class CapabilitySnapshotRead(BaseModel):
    file_path: str
    doctor: OpenCLIDoctorRead
    platforms: list[str]

