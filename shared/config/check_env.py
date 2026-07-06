"""환경설정 확인 스크립트 (Story 1.1 AC-3).

실행: uv run python -m shared.config.check_env
로더가 루트 .env를 읽어 값을 반환하는지 확인한다. 비밀 값은 마스킹해 출력한다.
"""

from shared.config.settings import ROOT_DIR, get_settings


def mask(value: str) -> str:
    if not value:
        return "(미설정 — Story 1.4에서 Supabase 준비 시 입력)"
    if len(value) <= 8:
        return "****"
    return value[:4] + "…" + value[-4:]


def main() -> None:
    s = get_settings()
    print(f".env 위치      : {ROOT_DIR / '.env'} (존재: {(ROOT_DIR / '.env').exists()})")
    print(f"SUPABASE_URL  : {mask(s.supabase_url)}")
    print(f"SUPABASE_KEY  : {mask(s.supabase_key)}")
    print(f"OLLAMA_HOST   : {s.ollama_host}")
    print("설정 로더 정상 동작 ✔")


if __name__ == "__main__":
    main()
