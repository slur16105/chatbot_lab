"""채점 입력 생성 — responses에서 채점에 필요한 것만 추출 (Story 3.3 Task 2).

실행:
  uv run python -m shared.eval.judge_prep                    # 최신 responses
  uv run python -m shared.eval.judge_prep responses-XXX.json

산출: judge-input-{run_id}.json — id·질문·gold(+type)·4봇 답변 텍스트.
references 본문·metrics는 제외(채점은 답변 의미 동일성만 — 루브릭 참조), error 건은 null(=미응답 판정 대상).
종료 코드: 0 = 생성 / 1 = 입력 없음·이상.
"""

import json
import sys
from pathlib import Path

from shared.eval.metrics import classify, find_input

RESULTS_DIR = Path(__file__).resolve().parent / "results"
BOTS = ["plain", "basic", "langchain", "langgraph"]


def main() -> int:
    src = find_input(sys.argv)
    if src is None:
        print("❌ responses 파일이 없습니다", file=sys.stderr)
        return 1
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
        records = data["records"]
        run_id = data["run_id"]
    except (ValueError, KeyError, OSError) as e:
        print(f"❌ 입력 파일 이상({src.name}): {e}", file=sys.stderr)
        return 1
    if data.get("partial"):
        print(f"⚠ partial 수집({len(records)}건) 기준 채점 입력", flush=True)

    items = []
    for r in records:
        answers = {}
        for bot in BOTS:
            b = r["bots"].get(bot)
            # answer가 비어있지 않은 문자열일 때만 채점 대상 — 기형 봉투의 None/비문자열 유출 방지 (리뷰 반영)
            a = b.get("answer") if classify(b) == "ok" else None
            answers[bot] = a if isinstance(a, str) and a.strip() else None  # None = 미응답
        items.append({
            "id": r["id"],
            "type": r["type"],
            "question": r["question"],
            "gold": r["answer"],
            "answers": answers,
        })

    out = RESULTS_DIR / f"judge-input-{run_id}.json"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        {"run_id": run_id, "partial_source": bool(data.get("partial")), "items": items},
        ensure_ascii=False, indent=1), encoding="utf-8")  # partial 표식 전파 (리뷰 반영)
    tmp.rename(out)
    print(f"채점 입력 생성: {out} (문항 {len(items)}건)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
