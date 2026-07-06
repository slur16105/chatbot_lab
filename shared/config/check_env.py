"""환경설정 확인 스크립트 (Story 1.1 AC-3).

실행: uv run python -m shared.config.check_env
로더가 루트 .env를 읽어 값을 반환하는지 확인한다. 비밀 값은 마스킹해 출력한다.

종료 코드: 0 = 정상 / 1 = 설정 오류(.env 부재, OLLAMA_HOST 공백).
Supabase 키 공란은 Story 1.4 전까지 허용되므로 경고만 출력한다.
"""

import sys

from shared.config.settings import ROOT_DIR, get_settings


def mask(value: str) -> str:
    if not value:
        return "(미설정)"
    return value[:4] + "…"


def main() -> int:
    env_path = ROOT_DIR / ".env"
    s = get_settings()
    errors: list[str] = []
    warnings: list[str] = []

    if not env_path.exists():
        errors.append(f".env 파일이 없습니다: {env_path} — cp .env.example .env 로 생성하세요")
    if not s.ollama_host:
        errors.append("OLLAMA_HOST가 비어 있습니다 — .env에서 값을 지우면 기본값 대신 빈 값이 됩니다")
    if not s.supabase_url or not s.supabase_key:
        warnings.append("SUPABASE_URL/KEY 미설정 — Story 1.4(인덱싱) 전까지는 비워둬도 됩니다")

    print(f".env 위치      : {env_path} (존재: {env_path.exists()})")
    print(f"SUPABASE_URL  : {mask(s.supabase_url)}")
    print(f"SUPABASE_KEY  : {mask(s.supabase_key)}")
    print(f"OLLAMA_HOST   : {s.ollama_host or '(비어 있음)'}")

    for w in warnings:
        print(f"⚠️  {w}")
    if errors:
        for e in errors:
            print(f"❌ {e}")
        return 1

    print("설정 로더 정상 동작 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
