"""plain-chatbot 스모크 테스트 (Story 2.1 AC 검증 — 실행형 스크립트 관례).

실행 (서버가 :8001에 떠 있는 상태에서):
  uv run python plain-chatbot/smoke_test.py

검사 항목:
- POST /ask 가 200 + AD-4 봉투로 응답 (필드 존재·타입, null 없음)
- Plain 규격: references == [], sub_questions == [], iterations == 0
- metrics: latency_ms > 0, 1회차 tokens > 0 (AD-4 값 의미론)
- **동일 질문 반복 호출**(2회차): ollama 프롬프트 캐시 적중 경로에서도 200 유지
  (캐시 적중 시 prompt_eval_count가 생략될 수 있어 2회차 tokens_prompt는 0 허용)
- 빈 질문("")·공백 질문이 422로 거부
- 한국어 질문에 한국어 답변 (FR-4)

종료 코드: 0 = 통과 / 1 = 실패.
"""

import re
import sys

import httpx

from shared.config.experiment import PORT_PLAIN, TIMEOUT_S

URL = f"http://localhost:{PORT_PLAIN}/ask"
QUESTION = "대한민국의 수도는 어디인가요?"


def call(question: str) -> httpx.Response:
    return httpx.post(URL, json={"question": question}, timeout=TIMEOUT_S)


def check_envelope(body: dict, *, require_prompt_tokens: bool, label: str) -> list[str]:
    errors: list[str] = []

    expected = {"answer": str, "references": list, "sub_questions": list, "iterations": int, "metrics": dict}
    for field, typ in expected.items():
        if not isinstance(body.get(field), typ):
            errors.append(f"[{label}] 봉투 필드 '{field}' 누락 또는 타입 이상: {body.get(field)!r}")

    if body.get("references") != []:
        errors.append(f"[{label}] references는 []여야 함: {body.get('references')!r}")
    if body.get("sub_questions") != []:
        errors.append(f"[{label}] sub_questions는 []여야 함: {body.get('sub_questions')!r}")
    if body.get("iterations") != 0:
        errors.append(f"[{label}] iterations는 0이어야 함: {body.get('iterations')!r}")

    m = body.get("metrics") or {}
    if not (isinstance(m.get("latency_ms"), int) and m["latency_ms"] > 0):
        errors.append(f"[{label}] latency_ms > 0 이어야 함: {m.get('latency_ms')!r}")
    if require_prompt_tokens and not (isinstance(m.get("tokens_prompt"), int) and m["tokens_prompt"] > 0):
        errors.append(f"[{label}] tokens_prompt > 0 이어야 함: {m.get('tokens_prompt')!r}")
    if not isinstance(m.get("tokens_prompt"), int):
        errors.append(f"[{label}] tokens_prompt 정수 아님: {m.get('tokens_prompt')!r}")
    if not isinstance(m.get("tokens_completion"), int):
        errors.append(f"[{label}] tokens_completion 정수 아님: {m.get('tokens_completion')!r}")

    if not re.search(r"[가-힣]", body.get("answer", "")):
        errors.append(f"[{label}] 답변에 한국어가 없음 (FR-4 위반)")

    return errors


def main() -> int:
    errors: list[str] = []

    # 1·2회차: 동일 질문 반복 — 2회차가 ollama 프롬프트 캐시 적중 경로를 밟는다 (리뷰 반영)
    for i, label in ((1, "1회차"), (2, "2회차·캐시경로")):
        try:
            resp = call(QUESTION)
        except httpx.HTTPError as e:
            print(f"❌ [{label}] 서버 호출 실패: {e} — 서버가 :{PORT_PLAIN}에 떠 있나요?", file=sys.stderr)
            return 1
        if resp.status_code != 200:
            print(f"❌ [{label}] HTTP {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
            return 1
        try:
            body = resp.json()
        except ValueError:
            print(f"❌ [{label}] 응답이 JSON이 아님: {resp.text[:120]!r}", file=sys.stderr)
            return 1
        if i == 1:
            print(f"질문   : {QUESTION}")
        print(f"[{label}] 답변: {body.get('answer', '')[:60]} / metrics: {body.get('metrics')}")
        errors += check_envelope(body, require_prompt_tokens=(i == 1), label=label)

    # 빈·공백 질문은 422로 거부돼야 함 (리뷰 반영)
    for bad in ("", "   \n"):
        r = call(bad)
        if r.status_code != 422:
            errors.append(f"빈 질문 {bad!r}에 422 기대, 실제 {r.status_code}")

    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print("스모크 테스트 통과 ✔ — AD-4 봉투·Plain 규격·반복 호출·빈 질문 거부·한국어 응답 확인")
    return 0


if __name__ == "__main__":
    sys.exit(main())
