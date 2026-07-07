"""4개 챗봇 일괄 기동 + 동일 조건 검증 (Story 2.5, FR-8/9/17).

실행:
  uv run python run_all.py           # 4개 서버 기동, Ctrl-C로 전체 종료
  uv run python run_all.py --smoke   # 기동→검증→종료 자동 (AC 검증, exit 0/1)

--smoke 가 검증하는 것:
  1) 같은 질문을 4개 포트에 던져 4개 봉투가 각자의 방식으로 오는지 (FR-9)
     plain: references==[] / basic: 1≤references≤TOP_K, sub_questions==[] /
     langchain: sub_questions≥1 / langgraph: references>0, sub_questions==[], iterations 기록
  2) 공정성 정적 검사 — 앱 소스 전체(*.py)에 실험 리터럴 없음 + shared 부품 임포트 (FR-8/NFR-1)
  3) 부분 격리 — plain 강제 종료 후 나머지 3개 정상 응답 (FR-17)

안전장치(리뷰 반영):
  - 기동 전 포트 선점 검사 — 이전 세션의 스테일 서버를 상대로 검증하는 사고 차단
  - 기동 대기 중 자식 프로세스 사망 감지
  - SIGTERM에도 자식 정리(고아 프로세스 방지). SIGKILL은 원리상 불가 — 이때는 수동 정리 필요.
"""

import json
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

from shared.config.experiment import (
    PORT_BASIC_RAG,
    PORT_LANGCHAIN_RAG,
    PORT_LANGGRAPH_RAG,
    PORT_PLAIN,
    PORT_UI,
    TIMEOUT_S,
    TOP_K,
)

ROOT = Path(__file__).resolve().parent
UI_DIR = ROOT / "comparison-ui"
UI_PORT = PORT_UI  # AD-5 — 단일 정의 사용 (리뷰 반영)
SERVERS = [  # (이름, uvicorn 모듈, 포트)
    ("plain", "plain_chatbot.main:app", PORT_PLAIN),
    ("basic", "basic_rag_chatbot.main:app", PORT_BASIC_RAG),
    ("langchain", "langchain_rag_chatbot.main:app", PORT_LANGCHAIN_RAG),
    ("langgraph", "langgraph_rag_chatbot.main:app", PORT_LANGGRAPH_RAG),
]
HTTP_TIMEOUT = httpx.Timeout(TIMEOUT_S, read=TIMEOUT_S * 12)  # langgraph 최악 경로 기준

# 공정성 정적 검사 (NFR-1): 앱 패키지의 모든 .py — 하드코딩 목록 대신 glob (리뷰 반영)
APP_PACKAGES = [
    "plain-chatbot/plain_chatbot",
    "basic-rag-chatbot/basic_rag_chatbot",
    "langchain-rag-chatbot/langchain_rag_chatbot",
    "langgraph-rag-chatbot/langgraph_rag_chatbot",
]
FORBIDDEN = [
    # kwarg 문법과 dict 문법 양쪽을 잡는다 (리뷰 반영)
    (re.compile(r"temperature\s*[=:]\s*[\d.]"), "temperature 리터럴"),
    (re.compile(r"num_predict\s*[=:]\s*\d|[\"']num_predict[\"']\s*:"), "num_predict 리터럴"),
    (re.compile(r"num_ctx\s*[=:]\s*\d|[\"']num_ctx[\"']\s*:"), "num_ctx 리터럴"),
    (re.compile(r"\bk\s*=\s*\d"), "top-k 숫자 오버라이드"),
    (re.compile(r"port\s*=\s*\d{4}"), "포트 리터럴"),
    (re.compile(r"당신은"), "앱 로컬 시스템 프롬프트"),
    (re.compile(r"llama3\.1"), "모델명 리터럴"),
]
# RAG 3종은 shared 리트리버를 직접 임포트해야 한다 (AC-2 리트리버 동일성의 구조적 근거)
RETRIEVER_IMPORT = "from shared.db.retriever import"
RAG_PACKAGES = APP_PACKAGES[1:]


def load_smoke_question() -> str:
    """sample_questions.json에서 로드 — 하드코딩 드리프트 방지 (리뷰 반영)."""
    samples = json.loads((ROOT / "shared/data/sample_questions.json").read_text(encoding="utf-8"))
    return samples[1]["question"]  # Jenny Bae 비교 질문 — 4단계 차이가 잘 드러남


def port_in_use(port: int) -> bool:
    try:
        httpx.get(f"http://localhost:{port}/openapi.json", timeout=1)
        return True  # 응답 여부와 무관하게 뭔가 듣고 있음
    except httpx.ConnectError:
        return False
    except httpx.HTTPError:
        return True


def start(server, log_dir: Path | None) -> subprocess.Popen:
    name, module, port = server
    log = open(log_dir / f"{name}.log", "w") if log_dir else None  # noqa: SIM115 — 프로세스 수명과 동일
    proc = subprocess.Popen(
        ["uv", "run", "uvicorn", module, "--port", str(port)],
        cwd=ROOT,
        stdout=log,
        stderr=subprocess.STDOUT if log else None,
    )
    print(f"[run_all] {name} :{port} 기동 (pid {proc.pid})", flush=True)
    return proc


def wait_healthy(proc: subprocess.Popen, port: int, name: str, tries: int = 30) -> bool:
    for _ in range(tries):
        if proc.poll() is not None:  # 자식이 죽었으면 스테일 서버 200에 속지 않는다 (리뷰 Critical)
            print(f"❌ {name} :{port} 프로세스 종료됨 (exit {proc.returncode}) — 로그 확인", file=sys.stderr)
            return False
        try:
            if httpx.get(f"http://localhost:{port}/openapi.json", timeout=2).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(1)
    print(f"❌ {name} :{port} 기동 실패(응답 없음)", file=sys.stderr)
    return False


def ask(port: int, question: str) -> tuple[dict | None, str]:
    """(봉투 dict | None, 실패 사유) — 503과 다운을 구분해 보고 (리뷰 반영)."""
    try:
        r = httpx.post(f"http://localhost:{port}/ask", json={"question": question}, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError as e:
        return None, f"연결 실패: {e}"
    if r.status_code != 200:
        return None, f"HTTP {r.status_code}: {r.text[:100]}"
    try:
        return r.json(), ""
    except ValueError:
        return None, f"JSON 아님: {r.text[:80]!r}"


def check_envelopes(bodies: dict) -> list[str]:
    """단계별 봉투 형상 검증 (AC-1) — 키 누락도 오류로 적재(KeyError 크래시 방지, 리뷰 반영)."""
    errors: list[str] = []

    def get(name: str, field: str):
        v = (bodies.get(name) or {}).get(field)
        if v is None:
            errors.append(f"{name}: 봉투 필드 '{field}' 누락")
        return v

    if get("plain", "references") != []:
        errors.append("plain: references가 비어있지 않음")
    basic_refs = get("basic", "references") or []
    if not 1 <= len(basic_refs) <= TOP_K:
        errors.append(f"basic: 검색 1회면 references 1~{TOP_K}건이어야 함 (실제 {len(basic_refs)})")
    if get("basic", "sub_questions") != []:
        errors.append("basic: sub_questions는 []여야 함")
    if len(get("langchain", "sub_questions") or []) < 1:
        errors.append("langchain: sub_questions 없음")
    if not (get("langgraph", "references") or []):
        errors.append("langgraph: references 비어 있음")
    if get("langgraph", "sub_questions") != []:
        errors.append("langgraph: sub_questions는 []여야 함 (분해는 3단계 전용)")
    if not isinstance(get("langgraph", "iterations"), int):
        errors.append("langgraph: iterations 정수 아님")
    for name in bodies:
        m = (bodies.get(name) or {}).get("metrics") or {}
        if not (m.get("latency_ms", 0) > 0 and m.get("tokens_completion", 0) > 0):
            errors.append(f"{name}: metrics 이상 {m}")
    return errors


def check_fairness() -> list[str]:
    """공정성 정적 검사 (AC-2, NFR-1).

    증거력의 정확한 범위: '앱 로컬 오버라이드 리터럴 부재 + shared 부품 임포트 존재'.
    값 동일성 자체는 shared 단일 정의 구조(AD-6)가 보장한다.
    """
    errors: list[str] = []
    for pkg in APP_PACKAGES:
        files = sorted((ROOT / pkg).glob("**/*.py"))  # 새 파일도 자동 포함 (리뷰 반영)
        if not files:
            errors.append(f"{pkg}: 파이썬 파일 없음 — 경로 확인")
            continue
        pkg_code = ""
        for f in files:
            src = f.read_text(encoding="utf-8")
            code = "\n".join(ln for ln in src.splitlines() if not ln.strip().startswith("#"))
            pkg_code += code
            for pattern, label in FORBIDDEN:
                if pattern.search(code):
                    errors.append(f"{f.relative_to(ROOT)}: {label} 발견 — 실험 값은 shared에서만")
        if "from shared." not in pkg_code:
            errors.append(f"{pkg}: shared 임포트 없음 — 공통 기반 미사용 의심")
        if pkg in RAG_PACKAGES and RETRIEVER_IMPORT not in pkg_code:
            errors.append(f"{pkg}: shared 리트리버 임포트 없음 — 검색 경로 동일성(AD-3) 의심")
    return errors


def smoke(procs: dict) -> int:
    errors: list[str] = []
    question = load_smoke_question()

    # 1) 같은 질문 → 4개 봉투 (AC-1)
    print(f"[스모크] 같은 질문 4포트 전송: {question}", flush=True)
    bodies = {}
    for name, _, port in SERVERS:
        body, why = ask(port, question)
        bodies[name] = body
        if body:
            print(f"  {name:9} refs={len(body.get('references') or [])} subs={len(body.get('sub_questions') or [])} iters={body.get('iterations')} | {(body.get('answer') or '')[:40]}", flush=True)
        else:
            errors.append(f"{name}: 응답 실패 — {why}")
    errors += check_envelopes(bodies)

    # 2) 공정성 정적 검사 (AC-2)
    fairness = check_fairness()
    print(f"[스모크] 공정성 정적 검사: {'통과' if not fairness else f'위반 {len(fairness)}건'}", flush=True)
    errors += fairness

    # 3) 부분 격리 — plain 강제 종료 후 나머지 3개 정상 (AC-3)
    print("[스모크] plain 강제 종료 → 나머지 3개 확인", flush=True)
    procs["plain"].kill()
    procs["plain"].wait()
    for name, _, port in SERVERS[1:]:
        body, why = ask(port, question)
        if body is None:
            errors.append(f"부분 격리 실패: plain 종료 후 {name} — {why}")
        else:
            print(f"  {name} 정상 ✔", flush=True)

    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print("run_all 스모크 통과 ✔ — 4봉투 형상·공정성·부분 격리 확인")
    return 0


def main() -> int:
    smoke_mode = "--smoke" in sys.argv

    # 스테일 서버 사고 차단 (리뷰 Critical): 기동 전 포트가 비어 있어야 한다
    busy = [(n, p) for n, _, p in SERVERS if port_in_use(p)]
    if busy:
        for n, p in busy:
            print(f"❌ 포트 :{p}({n})가 이미 사용 중 — 이전 서버를 종료한 뒤 다시 실행하세요", file=sys.stderr)
        return 1

    log_dir = Path(tempfile.mkdtemp(prefix="run_all_")) if smoke_mode else None
    if log_dir:
        print(f"[run_all] 서버 로그: {log_dir}", flush=True)

    procs: dict[str, subprocess.Popen] = {}
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))  # finally 경로 유도

    try:
        for server in SERVERS:
            procs[server[0]] = start(server, log_dir)
        for name, _, port in SERVERS:
            if not wait_healthy(procs[name], port, name):
                return 1

        # 비교 UI 포함 기동 (Story 4.5, AR-11) — 스모크 모드에선 서버 4개만
        ui_started = False
        if not smoke_mode and (UI_DIR / "package.json").exists():
            if port_in_use(UI_PORT):
                print(f"❌ 포트 :{UI_PORT}(UI)가 이미 사용 중", file=sys.stderr)
                return 1
            try:
                # 프로세스 그룹으로 띄워 SIGKILL 시에도 next dev 고아 방지 (리뷰 반영)
                procs["ui"] = subprocess.Popen(["npm", "run", "dev"], cwd=UI_DIR, start_new_session=True)
            except FileNotFoundError:
                print("❌ npm을 찾을 수 없습니다 — Node.js 설치 확인", file=sys.stderr)
                return 1
            print(f"[run_all] comparison-ui :{UI_PORT} 기동 (pid {procs['ui'].pid})", flush=True)
            # UI 헬스 대기 — 죽었으면 즉시 보고 (리뷰 반영)
            for _ in range(60):
                if procs["ui"].poll() is not None:
                    print(f"❌ UI 프로세스 종료됨 (exit {procs['ui'].returncode}) — npm install 했는지 확인", file=sys.stderr)
                    return 1
                try:
                    if httpx.get(f"http://localhost:{UI_PORT}/", timeout=2).status_code == 200:
                        ui_started = True
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(1)
            if not ui_started:
                print(f"❌ UI :{UI_PORT} 기동 실패(응답 없음)", file=sys.stderr)
                return 1

        if smoke_mode:
            return smoke(procs)

        tail = f" + UI — http://localhost:{UI_PORT}" if ui_started else " (UI 없음 — comparison-ui 미설치)"
        print(f"[run_all] 서버 4개{tail} · Ctrl-C로 전체 종료", flush=True)
        # signal.pause()는 자식 사망(SIGCHLD)에도 깨어나 전체를 내려버림 — FR-17(부분 격리 시연)과
        # 정반대 동작이라 sleep 루프로 교체. 죽은 봇이 있어도 나머지는 계속 산다 (4.x 검증 중 발견한 결함)
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        return 0
    finally:
        import os
        for name, proc in procs.items():
            if proc.poll() is None:
                proc.terminate()
        for name, proc in procs.items():
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                if name == "ui":  # npm 트리 전체 정리 — next dev 고아 방지 (리뷰 반영)
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        proc.kill()
                else:
                    proc.kill()
        print("[run_all] 전체 종료", flush=True)


if __name__ == "__main__":
    sys.exit(main())
