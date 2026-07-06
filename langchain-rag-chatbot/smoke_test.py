"""langchain-rag-chatbot 스모크 테스트 (Story 2.3 AC 검증 — 실행형 스크립트 관례).

실행 (서버가 :8003에 떠 있는 상태에서):
  uv run python langchain-rag-chatbot/smoke_test.py

검사 항목 (2.2 스모크 패턴 계승 + 3단계 규격):
- 멀티홉 질문에서 **sub_questions ≥ 2** 하드 게이트 (FR-6/AC-1·2)
- references 합집합에 gold doc_id 포함, doc_id 중복 없음 (AC-3)
- iterations == 0 (재검색은 4단계 전용), 봉투 정합, 한국어 답변, 빈 질문 422

종료 코드: 0 = 통과 / 1 = 실패.
"""

import json
import re
import sys
from pathlib import Path

import httpx

from shared.config.experiment import PORT_LANGCHAIN_RAG, TIMEOUT_S

URL = f"http://localhost:{PORT_LANGCHAIN_RAG}/ask"
DATA = Path(__file__).resolve().parents[1] / "shared" / "data"
# 멀티홉(비교형) 질문 — 분해 2개 이상이 자연스러운 케이스로 고정 (2.2 검증 세트)
SMOKE_IDS = [
    "5a758ce05542992db947367c",  # Jenny Bae vs Lionel Richie — 비교형
    "5a7ec95b55429934daa2fc67",  # Gregory La Cava · Mike Judge — 둘 다 ~인가
]
HTTP_TIMEOUT = httpx.Timeout(TIMEOUT_S, read=TIMEOUT_S * 3)  # 분해+다중 검색+최종 직렬


def load_cases() -> list[dict]:
    qs = {q["id"]: q for q in json.loads((DATA / "hotpotqa_ko.json").read_text(encoding="utf-8"))}
    missing = [i for i in SMOKE_IDS if i not in qs]
    if missing:
        print(f"❌ 스모크 ID가 데이터에 없음(데이터 재생성됨?): {missing}", file=sys.stderr)
        sys.exit(1)
    return [qs[i] for i in SMOKE_IDS]


def check_parser() -> list[str]:
    """서버 없이 도는 파서 단위 검사 — 숫자 절단·메타 줄·중복 회귀 방지 (리뷰 반영)."""
    from langchain_rag_chatbot.chain import _parse_sub_questions

    errs: list[str] = []
    cases = [
        ("1. A의 생년은?\n2) B의 생년은?", ["A의 생년은?", "B의 생년은?"], "번호 제거"),
        ("1999년에 태어난 사람은 누구인가?", ["1999년에 태어난 사람은 누구인가?"], "숫자 시작 문장 보존"),
        ("하위 질문:\nA는 배우인가?\nA는 배우인가?", ["A는 배우인가?"], "헤더 제외·중복 제거"),
        ("", ["원질문"], "빈 출력 폴백"),
    ]
    for text, expected, label in cases:
        got = _parse_sub_questions(text, "원질문")
        if got != expected:
            errs.append(f"파서[{label}]: {got!r} != {expected!r}")
    return errs


def main() -> int:
    errors: list[str] = check_parser()
    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print("파서 단위 검사 ✔")
    cases = load_cases()

    for case in cases:
        q, gold = case["question"], set(case["supporting_doc_ids"])
        try:
            resp = httpx.post(URL, json={"question": q}, timeout=HTTP_TIMEOUT)
        except httpx.HTTPError as e:
            print(f"❌ 서버 호출 실패: {e} — 서버가 :{PORT_LANGCHAIN_RAG}에 떠 있나요?", file=sys.stderr)
            return 1
        if resp.status_code != 200:
            print(f"❌ HTTP {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
            return 1
        try:
            body = resp.json()
        except ValueError:
            print(f"❌ 응답이 JSON이 아님: {resp.text[:120]!r}", file=sys.stderr)
            return 1

        subs = body.get("sub_questions") or []
        refs = body.get("references") or []
        ref_ids = [r.get("doc_id") for r in refs]
        hit = bool(gold & set(ref_ids))
        print(f"{'◎' if hit else '○'} {q[:40]}")
        print(f"   분해({len(subs)}): {subs}")
        print(f"   답변: {body.get('answer', '')[:60]}")
        print(f"   references({len(ref_ids)}): {ref_ids}")
        print(f"   metrics: {body.get('metrics')}")

        # 3단계 규격 하드 게이트
        if len(subs) < 2:
            errors.append(f"'{q[:30]}…': sub_questions {len(subs)}개 — 멀티홉 분해 2개 이상 기대 (FR-6)")
        if len(set(ref_ids)) != len(ref_ids):
            errors.append(f"'{q[:30]}…': references doc_id 중복 (합집합 위반)")
        if not hit:
            errors.append(f"'{q[:30]}…': gold {sorted(gold)} 미포함")
        if body.get("iterations") != 0:
            errors.append(f"'{q[:30]}…': iterations는 0이어야 함 (4단계 전용)")
        m = body.get("metrics") or {}
        if not (isinstance(m.get("latency_ms"), int) and m["latency_ms"] > 0):
            errors.append(f"'{q[:30]}…': latency_ms > 0 이어야 함")
        if not (isinstance(m.get("tokens_prompt"), int) and m["tokens_prompt"] > 0):
            errors.append(f"'{q[:30]}…': tokens_prompt > 0 이어야 함 (2회 이상 호출 합산)")
        if not re.search(r"[가-힣]", body.get("answer", "")):
            errors.append(f"'{q[:30]}…': 답변에 한국어 없음 (FR-4)")

    # 빈 질문 422 — 서버 사망 시에도 진단 메시지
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
    print(f"스모크 테스트 통과 ✔ — 질의 {len(cases)}건 분해≥2·gold 포함·합집합 무중복·봉투 정합")
    return 0


if __name__ == "__main__":
    sys.exit(main())
