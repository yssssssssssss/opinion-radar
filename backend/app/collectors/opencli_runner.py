from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass


class OpenCLIRunnerError(Exception):
    pass


class OpenCLINotFoundError(OpenCLIRunnerError):
    pass


class OpenCLITimeoutError(OpenCLIRunnerError):
    pass


class OpenCLICommandFailedError(OpenCLIRunnerError):
    def __init__(self, result: "OpenCLICommandResult") -> None:
        self.result = result
        super().__init__(result.stderr or result.stdout or "opencli command failed")


class OpenCLIJSONDecodeError(OpenCLIRunnerError):
    def __init__(self, result: "OpenCLICommandResult") -> None:
        self.result = result
        super().__init__("opencli stdout is not valid JSON")


@dataclass
class OpenCLICommandResult:
    command: list[str]
    exit_code: int
    stdout: str
    stderr: str


class OpenCLIRunner:
    def __init__(self, executable: str = "opencli") -> None:
        self.executable = executable

    def ensure_available(self) -> str:
        resolved = shutil.which(self.executable)
        if not resolved:
            raise OpenCLINotFoundError(f"{self.executable} not found in PATH")
        return resolved

    def run(self, args: list[str], *, timeout: int = 30) -> OpenCLICommandResult:
        executable = self.ensure_available()
        command = [executable, *args]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise OpenCLITimeoutError(
                f"opencli command timed out after {timeout}s: {' '.join(command)}"
            ) from exc

        return OpenCLICommandResult(
            command=command,
            exit_code=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )

    def run_json(self, args: list[str], *, timeout: int = 60):
        result = self.run(args, timeout=timeout)
        if result.exit_code != 0:
            raise OpenCLICommandFailedError(result)
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise OpenCLIJSONDecodeError(result) from exc
