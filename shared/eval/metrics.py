"""지표 산출 — recall·latency·tokens 봇별 집계 (Story 3.2, FR-11/13).

실행:
  uv run python -m shared.eval.metrics                    # 최신 responses 파일
  uv run python -m shared.eval.metrics responses-XXX.json # 지정 파일

산출:
- recall (RAG 3종만, plain 제외 — 검색이 없으니 대상 아님):
    · doc_recall  = 문항별 (references에 포함된 gold 문서 수 / gold 문서 수)의 평균
    · full_recall = gold 문서가 전부 references에 포함된 문항 비율
  모집단은 봉투 references — AD-4 "전체 검색 라운드 합집합" 기준.
  (k 절단은 하지 않는다 — 검색단 top-k가 이미 references에 반영돼 있음. FR-11의 recall@k 의미론.)
- latency_ms / tokens_prompt / tokens_completion: 봇별 평균·중앙값 (FR-13)
- 유형별(bridge/comparison) 분해 포함 — 3.4 리포트가 재계산 없이 사용 (AD-9 이음새)
- error 건과 기형 봉투는 해당 봇 집계에서 제외하고 개수 기록 (3.1 실패 격리와 짝)
- 봇별 오류 수가 다르면 비교 기준이 어긋나므로 경고를 출력·기록한다 (NFR-1)

저장: shared/eval/results/metrics-{run_id}.json (원자적).
종료 코드: 0 = 산출 완료 / 1 = 입력 파일 없음·이상.
"""

import json
import statistics
import sys
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"
BOTS = ["plain", "basic", "langchain", "langgraph"]
RAG_BOTS = ["basic", "langchain", "langgraph"]  # recall 대상 (AC-3: plain 제외)


def find_input(argv: list[str]) -> Path | None:
    if len(argv) > 1:
        p = Path(argv[1])
        if not p.is_absolute() and not p.exists():
            p = RESULTS_DIR / argv[1]
        return p if p.is_file() else None
    candidates = [p for p in RESULTS_DIR.glob("responses-*.json") if p.is_file()]
    return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None  # mtime 기준 최신


def classify(b) -> str:
    """봇 결과 판별: 'ok' | 'error'(수집기 마커) | 'malformed'(기형 봉투 — 크래시 대신 제외, 리뷰 반영)."""
    if not isinstance(b, dict):
        return "malformed"
    if set(b) == {"error"}:  # 수집기의 오류 마커 규약과 정확히 일치시킴
        return "error"
    m = b.get("metrics")
    if not isinstance(m, dict) or not all(isinstance(m.get(k), int) for k in ("latency_ms", "tokens_prompt", "tokens_completion")):
        return "malformed"
    refs = b.get("references")
    if not isinstance(refs, list) or not all(isinstance(r, dict) for r in refs):
        return "malformed"
    return "ok"


def agg(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "mean": None, "median": None}
    return {
        "count": len(values),
        "mean": round(statistics.mean(values), 1),
        "median": round(statistics.median(values), 1),
    }


def compute(records: list[dict]) -> dict:
    bots: dict[str, dict] = {}
    for bot in BOTS:
        ok_rows, errors, malformed = [], 0, 0
        for r in records:
            b = r["bots"].get(bot, {"error": "누락"})
            kind = classify(b)
            if kind == "ok":
                ok_rows.append((r, b))
            elif kind == "error":
                errors += 1
            else:
                malformed += 1

        entry: dict = {
            "answered": len(ok_rows),
            "errors": errors,
            "malformed": malformed,
            "latency_ms": agg([b["metrics"]["latency_ms"] for _, b in ok_rows]),
            "tokens_prompt": agg([b["metrics"]["tokens_prompt"] for _, b in ok_rows]),
            "tokens_completion": agg([b["metrics"]["tokens_completion"] for _, b in ok_rows]),
        }

        if bot in RAG_BOTS:
            doc_recalls, full_hits = [], []
            by_type: dict[str, dict[str, list]] = {}
            for r, b in ok_rows:
                gold = set(r["supporting_doc_ids"])
                if not gold:  # gold 없는 문항 방어 (0나눗셈 차단)
                    continue
                got = {ref.get("doc_id") for ref in b["references"]}
                dr = len(gold & got) / len(gold)
                fh = gold <= got
                doc_recalls.append(dr)
                full_hits.append(fh)
                slot = by_type.setdefault(r["type"], {"doc": [], "full": []})
                slot["doc"].append(dr)
                slot["full"].append(fh)
            entry["recall"] = {
                "count": len(doc_recalls),  # recall 표본 수 — answered와 다를 수 있음을 명시 (리뷰 반영)
                "doc_recall_mean": round(statistics.mean(doc_recalls), 4) if doc_recalls else None,
                "full_recall_rate": round(sum(full_hits) / len(full_hits), 4) if full_hits else None,
                "by_type": {
                    t: {
                        "doc_recall_mean": round(statistics.mean(v["doc"]), 4),
                        "full_recall_rate": round(sum(v["full"]) / len(v["full"]), 4),
                        "count": len(v["doc"]),
                    }
                    for t, v in sorted(by_type.items())
                },
            }
        bots[bot] = entry
    return bots


def fmt(v) -> str:
    """표 표시용 — 값 0과 '집계 불능(None)'을 구분한다 (리뷰 반영: falsy 함정 금지)."""
    return "-" if v is None else str(v)


def main() -> int:
    src = find_input(sys.argv)
    if src is None:
        print("❌ responses 파일이 없습니다 — 먼저 shared.eval.collect를 실행하세요", file=sys.stderr)
        return 1

    try:
        data = json.loads(src.read_text(encoding="utf-8"))
        records = data["records"]
        run_id = data["run_id"]
    except (ValueError, KeyError, OSError) as e:
        print(f"❌ 입력 파일 이상({src.name}): {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    if not records:
        print(f"❌ {src.name}: 레코드 0건", file=sys.stderr)
        return 1
    if data.get("partial"):
        print(f"⚠ 주의: {src.name}은 partial=true (중단된 수집, {len(records)}/{data.get('total_questions', '?')}건) — 지표는 부분 데이터 기준", flush=True)

    bots = compute(records)

    # 봇별 응답 모수가 다르면 비교 기준이 어긋난다 — 표면화 (NFR-1, 리뷰 반영)
    answered = {b: e["answered"] for b, e in bots.items()}
    uneven = len(set(answered.values())) > 1
    if uneven:
        print(f"⚠ 비교 주의: 봇별 정상 응답 수가 다름 {answered} — 지표가 서로 다른 문항 집합 기준", flush=True)

    payload = {
        "run_id": run_id,
        "source": src.name,
        "partial_source": bool(data.get("partial")),
        "uneven_comparison": uneven,
        "questions": len(records),
        "bots": bots,
    }

    RESULTS_DIR.mkdir(exist_ok=True)  # 외부 경로 입력 시에도 저장 가능 (리뷰 반영)
    out = RESULTS_DIR / f"metrics-{run_id}.json"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.rename(out)

    print(f"\n지표 — run {run_id} (문항 {len(records)}건)")
    print(f"{'봇':<10} {'응답':>4} {'오류':>4} {'latency중앙(ms)':>15} {'tok_in평균':>10} {'tok_out평균':>11} {'doc_recall':>11} {'full_recall':>12}")
    for bot in BOTS:
        e = bots[bot]
        r = e.get("recall") or {}
        dr = "(제외)" if bot == "plain" else fmt(r.get("doc_recall_mean"))
        fr = "" if bot == "plain" else fmt(r.get("full_recall_rate"))
        print(
            f"{bot:<10} {e['answered']:>4} {e['errors'] + e['malformed']:>4} {fmt(e['latency_ms']['median']):>15} "
            f"{fmt(e['tokens_prompt']['mean']):>10} {fmt(e['tokens_completion']['mean']):>11} {dr:>11} {fr:>12}"
        )
    print(f"\n저장: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
