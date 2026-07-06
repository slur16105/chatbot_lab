"""langgraph-rag-chatbot 스모크 테스트 (Story 2.4 AC 검증 — 실행형 스크립트 관례).

실행 (서버가 :8004에 떠 있는 상태에서):
  uv run python langgraph-rag-chatbot/smoke_test.py

검사 항목:
- 재검색 유발 질문(1회 검색으로 gold 누락 실측 케이스)에서 **iterations ≥ 1** 하드 게이트 (AC-4)
- iterations ≤ MAX_ITERATIONS, references 무중복 합집합, sub_questions == [] (분해는 3단계 전용)
- 봉투 정합·한국어 답변·빈 질문 422 — 기존 패턴 계승

주의: 판단은 LLM이 내리므로 iterations 값 자체는 실행마다 다를 수 있다(1~3).
게이트는 "1회 이상"만 요구한다 — 이 케이스는 1회 검색으로 gold가 안 나오는 것을
실측(Story 2.4 Task 0)으로 확인한 브리지형 질문이라 '충분' 오판만 아니면 재검색이 발생한다.

종료 코드: 0 = 통과 / 1 = 실패.
"""

import json
import re
import sys
from pathlib import Path

import httpx

from shared.config.experiment import MAX_ITERATIONS, PORT_LANGGRAPH_RAG, TIMEOUT_S

URL = f"http://localhost:{PORT_LANGGRAPH_RAG}/ask"
DATA = Path(__file__).resolve().parents[1] / "shared" / "data"
# 브리지형: Fred(선수) 문서 → 팀명 단서 → 팀 문서 재검색 필요 (1회 검색 gold 누락 실측)
LOOP_CASE_ID = "5a7248665542990c210a40b1"
# 최악 경로: 검색(임베딩)4 + 판단4 + 재작성3 + 최종1 = 12회 직렬 호출, 각각 TIMEOUT_S까지 합법 (리뷰 반영)
HTTP_TIMEOUT = httpx.Timeout(TIMEOUT_S, read=TIMEOUT_S * 12)


def load_case() -> dict:
    qs = {q["id"]: q for q in json.loads((DATA / "hotpotqa_ko.json").read_text(encoding="utf-8"))}
    if LOOP_CASE_ID not in qs:
        print(f"❌ 스모크 ID가 데이터에 없음(데이터 재생성됨?): {LOOP_CASE_ID}", file=sys.stderr)
        sys.exit(1)
    return qs[LOOP_CASE_ID]


def main() -> int:
    errors: list[str] = []
    case = load_case()
    q, gold = case["question"], set(case["supporting_doc_ids"])

    try:
        resp = httpx.post(URL, json={"question": q}, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError as e:
        print(f"❌ 서버 호출 실패: {e} — 서버가 :{PORT_LANGGRAPH_RAG}에 떠 있나요?", file=sys.stderr)
        return 1
    if resp.status_code != 200:
        print(f"❌ HTTP {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
        return 1
    try:
        body = resp.json()
    except ValueError:
        print(f"❌ 응답이 JSON이 아님: {resp.text[:120]!r}", file=sys.stderr)
        return 1

    iters = body.get("iterations")
    refs = body.get("references") or []
    ref_ids = [r.get("doc_id") for r in refs]
    hit = gold & set(ref_ids)
    print(f"질문: {q}")
    print(f"iterations: {iters} / references({len(ref_ids)}): {ref_ids}")
    print(f"gold 포함: {sorted(hit)} / 답변: {body.get('answer', '')[:60]}")
    print(f"metrics: {body.get('metrics')}")

    # 4단계 규격 하드 게이트
    if not (isinstance(iters, int) and iters >= 1):
        errors.append(f"iterations {iters!r} — 재검색 1회 이상 기대 (AC-4)")
    if isinstance(iters, int) and iters > MAX_ITERATIONS:
        errors.append(f"iterations {iters} > 상한 {MAX_ITERATIONS}")
    if len(set(ref_ids)) != len(ref_ids):
        errors.append("references doc_id 중복 (합집합 위반)")
    if body.get("sub_questions") != []:
        errors.append("sub_questions는 []여야 함 (분해는 3단계 전용)")
    m = body.get("metrics") or {}
    if not (isinstance(m.get("latency_ms"), int) and m["latency_ms"] > 0):
        errors.append("latency_ms > 0 이어야 함")
    if not (isinstance(m.get("tokens_prompt"), int) and m["tokens_prompt"] > 0):
        errors.append("tokens_prompt > 0 이어야 함 (판단·재작성·최종 합산)")
    if not re.search(r"[가-힣]", body.get("answer", "")):
        errors.append("답변에 한국어 없음 (FR-4)")

    # 빈 질문 422
    try:
        for bad in ("", "  \n"):
            r = httpx.post(URL, json={"question": bad}, timeout=HTTP_TIMEOUT)
            if r.status_code != 422:
                errors.append(f"빈 질문 {bad!r}에 422 기대, 실제 {r.status_code}")
    except httpx.HTTPError as e:
        errors.append(f"후반 검증 중 서버 호출 실패: {e}")

    print()
    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print(f"스모크 테스트 통과 ✔ — 재검색 {iters}회 관찰·합집합 무중복·봉투 정합")
    return 0


if __name__ == "__main__":
    sys.exit(main())
