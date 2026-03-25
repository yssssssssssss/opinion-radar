from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_DATA_ROOT = ROOT_DIR / "data"


class Settings(BaseSettings):
    app_name: str = "Opinion Radar API"
    data_root: str = str(DEFAULT_DATA_ROOT)
    database_url: str = f"sqlite:///{DEFAULT_DATA_ROOT / 'db' / 'opinion_radar.db'}"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    backend_reload: bool = True
    cors_allow_origins: str = "http://127.0.0.1:5173,http://localhost:5173"
    opinion_radar_llm_provider: str = "custom"
    opinion_radar_llm_base_url: str = "https://new.xychatai.com/codex/v1"
    opinion_radar_llm_model: str = "gpt-5.4-xhigh"
    opinion_radar_llm_reasoning_effort: str = "high"
    opinion_radar_llm_disable_response_storage: bool = True
    opinion_radar_llm_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_allow_origins_list(self) -> list[str]:
        return [item.strip() for item in self.cors_allow_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
