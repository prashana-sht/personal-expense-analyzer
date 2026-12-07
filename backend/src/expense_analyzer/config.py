from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
_BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
_PLACEHOLDER_KEYS = {"", "your-api-key", "your-api-key-here"}


def _read_env_key(path: Path, key: str) -> str:
    if not path.exists():
        return ""
    for line in path.read_text().splitlines():
        line = line.strip()
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


class Settings(BaseSettings):
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Load root then backend so backend wins; placeholder keys are resolved below.
    model_config = SettingsConfigDict(
        env_file=(_ROOT_ENV, _BACKEND_ENV),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("llm_api_key")
    @classmethod
    def _resolve_api_key(cls, v: str) -> str:
        if v.strip() not in _PLACEHOLDER_KEYS:
            return v.strip()
        # A placeholder in backend/.env should not shadow a real key in root/.env.
        for path in (_BACKEND_ENV, _ROOT_ENV):
            candidate = _read_env_key(path, "LLM_API_KEY").strip()
            if candidate not in _PLACEHOLDER_KEYS:
                return candidate
        return ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
