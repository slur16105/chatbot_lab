"""basic-rag-chatbot 스모크 테스트 (Story 2.2 AC 검증 — 실행형 스크립트 관례).

실행 (서버가 :8002에 떠 있는 상태에서):
  uv run python basic-rag-chatbot/smoke_test.py

검사 항목:
- POST /ask 가 200 + AD-4 봉투 (2.1 스모크 패턴 계승)
- Basic RAG 규격: references 비어있지 않음(각 항목 doc_id/title/content), sub_questions == [], iterations == 0
- **RAG 하드 게이트**: 질문의 gold supporting_doc_ids 중 하나 이상이 references에 포함 (AC-4)
- 동일 질문 반복 호출(캐시 경로) 200 유지, 빈 질문 422, 한국어 답변

질문은 sample_questions에서 1.4 스모크로 "gold가 상위 4위 내 검색됨"이 확인된 것 사용
— 실패하면 검색이 아니라 앱 배선 문제다.

종료 코드: 0 = 통과 / 1 = 실패.
"""

import json
import re
import sys
from pathlib import Path

import httpx

from shared.config.experiment import PORT_BASIC_RAG, TIMEOUT_S

URL = f"http://localhost:{PORT_BASIC_RAG}/ask"
DATA = Path(__file__).resolve().parents[1] / "shared" / "data"
# 1.4 스모크에서 gold 문서가 상위 4위 내로 검색 확인된 질문 3건 — ID 고정(파일 순서 비의존, 리뷰 반영)
SMOKE_IDS = [
    "5a73984355429908901be307",  # "Fifteen" — gold 1위(0.656)
    "5a758ce05542992db947367c",  # Jenny Bae vs Lionel Richie
    "5a7ec95b55429934daa2fc67",  # Gregory La Cava · Mike Judge
]
# 검색+LLM이 직렬이라 요청 1건이 단일 홉 타임아웃을 넘을 수 있음 — 읽기 여유 3배 (리뷰 반영)
HTTP_TIMEOUT = httpx.Timeout(TIMEOUT_S, read=TIMEOUT_S * 3)


def load_cases() -> list[dict]:
    qs = {q["id"]: q for q in json.loads((DATA / "hotpotqa_ko.json").read_text(encoding="utf-8"))}
    missing = [i for i in SMOKE_IDS if i not in qs]
    if missing:
        print(f"❌ 스모크 ID가 데이터에 없음(데이터 재생성됨?): {missing} — SMOKE_IDS 갱신 필요", file=sys.stderr)
        sys.exit(1)
    return [qs[i] for i in SMOKE_IDS]


def main() -> int:
    errors: list[str] = []
    cases = load_cases()

    for case in cases:
        q, gold = case["question"], set(case["supporting_doc_ids"])
        try:
            resp = httpx.post(URL, json={"question": q}, timeout=HTTP_TIMEOUT)
        except httpx.HTTPError as e:
            print(f"❌ 서버 호출 실패: {e} — 서버가 :{PORT_BASIC_RAG}에 떠 있나요?", file=sys.stderr)
            return 1
        if resp.status_code != 200:
            print(f"❌ HTTP {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
            return 1
        try:
            body = resp.json()
        except ValueError:
            print(f"❌ 응답이 JSON이 아님: {resp.text[:120]!r}", file=sys.stderr)
            return 1

        refs = body.get("references") or []
        ref_ids = [r.get("doc_id") for r in refs]
        hit = bool(gold & set(ref_ids))
        print(f"{'◎' if hit else '○'} {q[:40]}")
        print(f"   답변: {body.get('answer', '')[:60]}")
        print(f"   references: {ref_ids}")

        # 봉투·규격
        if not refs:
            errors.append(f"'{q[:30]}…': references 비어 있음")
        if not all(r.get("doc_id") and isinstance(r.get("content"), str) for r in refs):
            errors.append(f"'{q[:30]}…': reference 항목에 doc_id/content 누락")
        if body.get("sub_questions") != []:
            errors.append(f"'{q[:30]}…': sub_questions는 []여야 함")
        if body.get("iterations") != 0:
            errors.append(f"'{q[:30]}…': iterations는 0이어야 함")
        m = body.get("metrics") or {}
        if not (isinstance(m.get("latency_ms"), int) and m["latency_ms"] > 0):
            errors.append(f"'{q[:30]}…': latency_ms > 0 이어야 함")
        if not re.search(r"[가-힣]", body.get("answer", "")):
            errors.append(f"'{q[:30]}…': 답변에 한국어 없음 (FR-4)")
        # RAG 하드 게이트 (AC-4)
        if not hit:
            errors.append(f"'{q[:30]}…': gold {sorted(gold)} 가 references에 없음")

    # 반복 호출(캐시 경로)·빈 질문 422 — 서버가 도중에 죽어도 진단 메시지로 (리뷰 반영)
    try:
        r2 = httpx.post(URL, json={"question": cases[0]["question"]}, timeout=HTTP_TIMEOUT)
        if r2.status_code != 200:
            errors.append(f"반복 호출에서 HTTP {r2.status_code} (캐시 경로 회귀)")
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
    print(f"스모크 테스트 통과 ✔ — 질의 {len(cases)}건 전부 gold 문서가 references에 포함, 봉투·반복·422 정합")
    return 0


if __name__ == "__main__":
    sys.exit(main())
