from pathlib import Path

from app.main import _ensure_local_runtime_ready
from app.core.config import settings


def test_ensure_local_runtime_ready_creates_data_root(tmp_path: Path) -> None:
    original_data_root = settings.data_root
    original_database_url = settings.database_url
    settings.data_root = str(tmp_path / "data-root")
    settings.database_url = f"sqlite:///{tmp_path / 'db' / 'bootstrap.db'}"
    try:
        _ensure_local_runtime_ready()
        assert Path(settings.data_root).exists()
        assert (tmp_path / "db").exists()
    finally:
        settings.data_root = original_data_root
        settings.database_url = original_database_url
