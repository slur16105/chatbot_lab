"""채점 결과 검증·분포 요약 (Story 3.3 Task 4, AC-3).

실행:
  uv run python -m shared.eval.judge_check                    # 최신 judgments
  uv run python -m shared.eval.judge_check judgments-XXX.json

검사: 스키마(전 문항×전 봇 커버, verdict 값 집합, reason 존재),
      responses의 문항 id 집합과 일치(같은 run_id 파일이 있으면).
출력: 봇별 정답/부분/오답/미응답 분포.
종료 코드: 0 = 검증 통과 / 1 = 위반.
"""

import json
import sys
from collections import Counter
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"
BOTS = ["plain", "basic", "langchain", "langgraph"]
VERDICTS = {"correct", "partial", "wrong", "no_answer"}


def main() -> int:
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
        if not src.is_absolute() and not src.exists():
            src = RESULTS_DIR / sys.argv[1]
    else:
        cands = [p for p in RESULTS_DIR.glob("judgments-*.json") if p.is_file()]
        src = max(cands, key=lambda p: p.stat().st_mtime) if cands else None
    if src is None or not src.is_file():
        print("❌ judgments 파일이 없습니다", file=sys.stderr)
        return 1

    try:
        data = json.loads(src.read_text(encoding="utf-8"))
        items = data["items"]
        run_id = data["run_id"]
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise ValueError("items가 dict 리스트가 아님")
    except (ValueError, KeyError, OSError) as e:
        print(f"❌ 파일 이상({src.name}): {e}", file=sys.stderr)
        return 1
    if not items:
        print(f"❌ {src.name}: 판정 0건", file=sys.stderr)
        return 1

    errors: list[str] = []
    if not data.get("judge"):
        errors.append("judge(채점 모델명) 누락")
    if not data.get("rubric_version"):
        errors.append("rubric_version 누락")

    seen_ids = set()
    dist: dict[str, Counter] = {bot: Counter() for bot in BOTS}
    for i, item in enumerate(items):
        qid = item.get("id")
        if not qid:
            errors.append(f"items[{i}]: id 누락")
            continue
        if qid in seen_ids:
            errors.append(f"{qid}: 중복 판정")
            continue  # 분포 표 이중 집계 방지 (리뷰 반영)
        seen_ids.add(qid)
        verdicts = item.get("verdicts") or {}
        for bot in BOTS:
            v = verdicts.get(bot)
            if not isinstance(v, dict):
                errors.append(f"{qid}: {bot} 판정 누락")
                continue
            if v.get("verdict") not in VERDICTS:
                errors.append(f"{qid}: {bot} verdict 값 이상 {v.get('verdict')!r}")
                continue
            if not v.get("reason"):
                errors.append(f"{qid}: {bot} reason 누락")
            dist[bot][v["verdict"]] += 1

    # 원본 responses와 문항 집합 대조 (있으면)
    resp = RESULTS_DIR / f"responses-{run_id}.json"
    if resp.exists():
        try:
            resp_ids = {r["id"] for r in json.loads(resp.read_text(encoding="utf-8"))["records"]}
            if seen_ids != resp_ids:
                errors.append(f"문항 집합 불일치: 채점 {len(seen_ids)}건 vs 수집 {len(resp_ids)}건 (누락 {len(resp_ids - seen_ids)}, 잉여 {len(seen_ids - resp_ids)})")
        except (ValueError, KeyError) as e:  # 대조는 부가 기능 — 손상 시 경고로 강등 (리뷰 반영)
            print(f"⚠ responses 대조 생략(파일 이상): {e}", flush=True)
    else:
        print("⚠ responses 원본이 없어 커버리지 대조 생략", flush=True)

    print(f"판정 분포 — run {run_id} (문항 {len(seen_ids)}건, judge={data.get('judge')}, rubric={data.get('rubric_version')})")
    print(f"{'봇':<10} {'정답':>5} {'부분':>5} {'오답':>5} {'미응답':>6} {'정답률':>7}")
    for bot in BOTS:
        c = dist[bot]
        total = sum(c.values())
        rate = f"{c['correct'] / total:.0%}" if total else "-"
        print(f"{bot:<10} {c['correct']:>5} {c['partial']:>5} {c['wrong']:>5} {c['no_answer']:>6} {rate:>7}")

    if errors:
        for e in errors[:20]:
            print(f"❌ {e}", file=sys.stderr)
        if len(errors) > 20:
            print(f"❌ ... 외 {len(errors) - 20}건", file=sys.stderr)
        return 1
    print("채점 파일 검증 통과 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
