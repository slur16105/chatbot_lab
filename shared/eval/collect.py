"""자동 수집 러너 — 평가 질문을 4개 챗봇에 순차 질의, 봉투 전문 수집 (Story 3.1, FR-10).

실행 (4개 서버가 떠 있는 상태에서 — `uv run python run_all.py` 별도 터미널):
  uv run python -m shared.eval.collect --limit 5     # 앞 5문항만
  uv run python -m shared.eval.collect               # 전체 200문항 (장시간)

동작:
- 질문마다 4봇을 **순차** 호출 — 같은 봇 동시 요청 금지 + 봇 간 병렬도 안 함
  (Ollama 생성이 직렬이라 병렬 시 latency에 큐 대기가 섞여 비교가 오염됨 — Epic 2 회고 액션 #4).
- 개별 실패·타임아웃은 해당 건만 {"error": ...}로 기록하고 계속 진행 (AC-2).
  연속 3회 실패한 봇은 이후 문항에서 건너뜀(서킷 브레이커 — 죽은 봇에 최대 24분×잔여 문항을 태우지 않기 위해).
- **문항마다 원자적 저장** — 중단(Ctrl-C·크래시)돼도 직전 문항까지 보존 ("partial": true 표시, 리뷰 반영).
- 결과는 shared/eval/results/responses-{run_id}.json — run_id는 타임스탬프+PID라 재실행마다
  새 파일, 덮어쓰기 없음 (AC-4: 실행 결과 보존 — NFR-2의 감사 가능성 측면.
  LLM 출력 자체의 실행 간 동일성은 보장 대상이 아님). 봉투 전문 + 질문·gold·type 보존 (AR-10).
- 참고: 요청당 read 타임아웃은 TIMEOUT_S×12 (langgraph 최악 직렬 경로, run_all과 동일 정책).
  이 한도 초과가 AC-2의 "타임아웃 실패"로 기록된다.

종료 코드: 0 = 완주 / 1 = 러너 자체 실패(사전 헬스체크 실패·데이터 이상·파일 오류).
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

from shared.config.experiment import (
    PORT_BASIC_RAG,
    PORT_LANGCHAIN_RAG,
    PORT_LANGGRAPH_RAG,
    PORT_PLAIN,
    TIMEOUT_S,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "hotpotqa_ko.json"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
BOTS = [  # (이름, 포트) — 비교 리포트의 단계 순서
    ("plain", PORT_PLAIN),
    ("basic", PORT_BASIC_RAG),
    ("langchain", PORT_LANGCHAIN_RAG),
    ("langgraph", PORT_LANGGRAPH_RAG),
]
HTTP_TIMEOUT = httpx.Timeout(TIMEOUT_S, read=TIMEOUT_S * 12)
REQUIRED_KEYS = {"id", "question", "answer", "type", "difficulty", "supporting_doc_ids"}
CIRCUIT_BREAK_AFTER = 3  # 봇별 연속 실패 상한 — 초과 시 해당 봇 스킵


def ask_bot(client: httpx.Client, port: int, question: str) -> dict:
    """봇 1회 호출 → 봉투 dict 또는 {"error": ...}. 러너를 죽이지 않는다 (AC-2)."""
    try:
        r = client.post(f"http://localhost:{port}/ask", json={"question": question})
    except httpx.HTTPError as e:
        return {"error": f"{type(e).__name__}: {e}"}
    if r.status_code != 200:
        return {"error": f"HTTP {r.status_code}: {r.text[:1000]}"}  # 기록엔 넉넉히 (진단용)
    try:
        data = r.json()
    except ValueError:
        return {"error": f"JSON 아님: {r.text[:500]!r}"}
    if not isinstance(data, dict):  # 비봉투 응답 방어 — 러너 크래시 방지 (리뷰 반영)
        return {"error": f"봉투 아님({type(data).__name__}): {str(data)[:200]}"}
    return data


def preflight(client: httpx.Client) -> bool:
    """시작 전 4봇 헬스체크 — 서버 전멸 상태로 몇 시간을 태우지 않는다 (리뷰 반영)."""
    ok = True
    for name, port in BOTS:
        try:
            healthy = client.get(f"http://localhost:{port}/openapi.json", timeout=3).status_code == 200
        except httpx.HTTPError:
            healthy = False
        if not healthy:
            print(f"❌ {name}(:{port}) 미기동 — run_all.py로 4개 서버를 먼저 띄우세요", file=sys.stderr)
            ok = False
    return ok


def save(out_path: Path, payload: dict) -> None:
    """원자적 저장 (tmp→rename) — 문항마다 호출해도 저렴(수 MB)."""
    tmp = out_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.rename(out_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="평가 질문 수집 러너 (FR-10)")
    parser.add_argument("--limit", type=int, default=None, help="앞 N문항만 (기본: 전체)")
    args = parser.parse_args()

    questions = json.loads(DATA.read_text(encoding="utf-8"))
    # 데이터 fail-fast — 수 시간 뒤 KeyError로 죽는 것 방지 (리뷰 반영)
    for i, q in enumerate(questions):
        missing = REQUIRED_KEYS - set(q)
        if missing:
            print(f"❌ 데이터 이상: 질문[{i}] 필드 누락 {missing}", file=sys.stderr)
            return 1

    if args.limit is not None:
        if args.limit < 1:
            print(f"❌ --limit은 1 이상이어야 합니다: {args.limit}", file=sys.stderr)
            return 1
        if args.limit > len(questions):
            print(f"⚠ --limit {args.limit} > 데이터 {len(questions)}건 — 전체 실행으로 진행", flush=True)
        questions = questions[: args.limit]
    total = len(questions)

    run_id = f"{datetime.now().astimezone().strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"  # 동시 실행 경합 제거
    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"responses-{run_id}.json"

    print(f"수집 시작 — 질문 {total}건 × 4봇, run_id={run_id}", flush=True)
    records: list[dict] = []
    failures = 0
    consecutive_fail = {name: 0 for name, _ in BOTS}
    started = time.perf_counter()

    def payload(partial: bool) -> dict:
        return {
            "run_id": run_id,
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "total_questions": total,
            "collected_questions": len(records),
            "partial": partial,
            "bot_failures": failures,
            "records": records,
        }

    try:
        with httpx.Client(timeout=HTTP_TIMEOUT) as client:
            if not preflight(client):
                return 1
            for i, q in enumerate(questions, 1):
                row = {
                    "id": q["id"],
                    "question": q["question"],
                    "answer": q["answer"],  # gold 정답 스팬 (채점 기준, AD-9)
                    "type": q["type"],      # bridge/comparison — 3.4 유형별 분해용
                    "difficulty": q["difficulty"],  # AD-9 계약 필드 보존
                    "supporting_doc_ids": q["supporting_doc_ids"],
                    "bots": {},
                }
                for name, port in BOTS:  # 순차 — 병렬 금지 (latency 왜곡 방지)
                    if consecutive_fail[name] >= CIRCUIT_BREAK_AFTER:
                        row["bots"][name] = {"error": f"skipped: 연속 {CIRCUIT_BREAK_AFTER}회 실패로 이후 건너뜀"}
                        failures += 1
                        continue
                    result = ask_bot(client, port, q["question"])
                    row["bots"][name] = result
                    if "error" in result:
                        failures += 1
                        consecutive_fail[name] += 1
                        print(f"  ⚠ {q['id']} {name}: {result['error'][:80]}", flush=True)
                    else:
                        consecutive_fail[name] = 0
                records.append(row)
                save(out_path, payload(partial=(i < total)))  # 문항마다 보존 (리뷰 반영)
                elapsed = time.perf_counter() - started
                print(f"진행 {i}/{total} (경과 {elapsed:.0f}초, 실패 {failures}건)", flush=True)
    except KeyboardInterrupt:
        save(out_path, payload(partial=True))
        print(f"\n중단됨 — {len(records)}/{total}건까지 저장: {out_path} (partial=true)", flush=True)
        return 1

    save(out_path, payload(partial=False))
    print(f"저장 완료: {out_path} (질문 {total}건, 봇 호출 실패 {failures}건)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
