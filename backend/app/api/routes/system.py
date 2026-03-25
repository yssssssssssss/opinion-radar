from fastapi import APIRouter, HTTPException

from app.collectors.opencli_runner import OpenCLIRunnerError
from app.schemas.system import CapabilitySnapshotRead, OpenCLIDoctorRead
from app.services.capability_audit_service import CapabilityAuditService

router = APIRouter(prefix="/api/system", tags=["system"])

SUPPORTED_PLATFORMS = ["xiaohongshu", "weibo", "zhihu", "smzdm"]


@router.get("/opencli/doctor", response_model=OpenCLIDoctorRead)
def run_opencli_doctor() -> OpenCLIDoctorRead:
    service = CapabilityAuditService()
    try:
        snapshot = service.snapshot(SUPPORTED_PLATFORMS)
    except OpenCLIRunnerError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return OpenCLIDoctorRead(
        command=snapshot.opencli_doctor.command,
        exit_code=snapshot.opencli_doctor.exit_code,
        stdout=snapshot.opencli_doctor.stdout,
        stderr=snapshot.opencli_doctor.stderr,
    )


@router.post("/opencli/capability-snapshot", response_model=CapabilitySnapshotRead)
def persist_capability_snapshot() -> CapabilitySnapshotRead:
    service = CapabilityAuditService()
    try:
        snapshot = service.snapshot(SUPPORTED_PLATFORMS)
        path = service.persist_snapshot(snapshot)
    except OpenCLIRunnerError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return CapabilitySnapshotRead(
        file_path=str(path),
        doctor=OpenCLIDoctorRead(
            command=snapshot.opencli_doctor.command,
            exit_code=snapshot.opencli_doctor.exit_code,
            stdout=snapshot.opencli_doctor.stdout,
            stderr=snapshot.opencli_doctor.stderr,
        ),
        platforms=SUPPORTED_PLATFORMS,
    )
