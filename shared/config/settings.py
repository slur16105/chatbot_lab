"""루트 .env 하나만 읽는 설정 로더 (아키텍처 AD-7).

- 비밀 정보는 프로젝트 루트의 `.env` 한 곳에만 둔다.
- 앱별 .env는 금지 — 4개 챗봇 앱과 모든 스크립트는 이 로더만 사용한다.
- 코드에 접속 정보 리터럴을 쓰지 않는다.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# shared/config/settings.py → 프로젝트 루트
ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    supabase_url: str = ""
    supabase_key: str = ""
    ollama_host: str = "http://localhost:11434"


@lru_cache
def get_settings() -> Settings:
    return Settings()
