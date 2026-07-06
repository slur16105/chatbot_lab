"""비교 리포트·그래프 생성 (Story 3.4, FR-14 — PRD 목표 2).

실행:
  uv run python -m shared.eval.report                 # 최신 run (metrics+judgments 쌍)
  uv run python -m shared.eval.report {run_id}        # 지정 run

입력: metrics-{run_id}.json (3.2) + judgments-{run_id}.json (3.3) — run_id 일치 강제.
산출: report-{run_id}.md + accuracy-{run_id}.svg (단계별 정답률 막대).

그래프는 신규 의존성 없이 자체 SVG 생성 — matplotlib 도입은 의존성 결정 사항이라 회피.
정답률 = correct / (correct+partial+wrong). no_answer(인프라 실패)는 분모 제외·별도 표기.
가중 정답률(partial=0.5)도 병기.

종료 코드: 0 = 생성 / 1 = 입력 없음·run 불일치.
"""

import json
import sys
from collections import Counter
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"
BOTS = ["plain", "basic", "langchain", "langgraph"]
BOT_LABEL = {"plain": "1. Plain", "basic": "2. Basic RAG", "langchain": "3. LangChain", "langgraph": "4. LangGraph"}
BAR_COLOR = {"plain": "#9aa0a6", "basic": "#7cb0f2", "langchain": "#5b8def", "langgraph": "#2f6be4"}


def find_run(argv: list[str]) -> str | None:
    if len(argv) > 1:
        return argv[1]
    pairs = []
    for m in RESULTS_DIR.glob("metrics-*.json"):
        rid = m.stem.removeprefix("metrics-")
        if (RESULTS_DIR / f"judgments-{rid}.json").is_file():
            pairs.append((m.stat().st_mtime, rid))
    return max(pairs)[1] if pairs else None


def load(run_id: str) -> tuple[dict, dict] | None:
    mp = RESULTS_DIR / f"metrics-{run_id}.json"
    jp = RESULTS_DIR / f"judgments-{run_id}.json"
    if not (mp.is_file() and jp.is_file()):
        print(f"❌ run {run_id}의 metrics/judgments 파일 쌍이 없습니다", file=sys.stderr)
        return None
    try:
        metrics = json.loads(mp.read_text(encoding="utf-8"))
        judgments = json.loads(jp.read_text(encoding="utf-8"))
        _ = judgments["items"], metrics["bots"]  # 필수 키 조기 검증 (리뷰 반영)
    except (ValueError, KeyError, OSError) as e:
        print(f"❌ 입력 파일 이상: {type(e).__name__}: {e}", file=sys.stderr)
        return None
    if metrics.get("run_id") != judgments.get("run_id"):
        print("❌ metrics와 judgments의 run_id 불일치 — 교차 오염 방지 중단", file=sys.stderr)
        return None
    return metrics, judgments


VALID_VERDICTS = {"correct", "partial", "wrong", "no_answer"}


def accuracy(items: list[dict]) -> dict:
    """봇별 (전체·유형별) 정답률 집계. 미지 verdict 발견 시 즉시 중단(judge_check 우회 방지, 리뷰 반영)."""
    out: dict[str, dict] = {}
    for bot in BOTS:
        c_all = Counter()
        by_type: dict[str, Counter] = {}
        for item in items:
            v = (item.get("verdicts") or {}).get(bot) or {}
            verdict = v.get("verdict")
            if verdict is None:
                continue
            if verdict not in VALID_VERDICTS:
                print(f"❌ 미지 verdict {verdict!r} ({item.get('id')}, {bot}) — judge_check를 먼저 통과시키세요", file=sys.stderr)
                raise SystemExit(1)
            c_all[verdict] += 1
            by_type.setdefault(item.get("type", "?"), Counter())[verdict] += 1

        def rates(c: Counter) -> dict:
            graded = c["correct"] + c["partial"] + c["wrong"]  # no_answer 제외
            return {
                "graded": graded,
                "no_answer": c["no_answer"],
                "correct": c["correct"],
                "partial": c["partial"],
                "wrong": c["wrong"],
                "accuracy": round(c["correct"] / graded, 4) if graded else None,
                "weighted": round((c["correct"] + 0.5 * c["partial"]) / graded, 4) if graded else None,
            }

        out[bot] = {"all": rates(c_all), "by_type": {t: rates(c) for t, c in sorted(by_type.items())}}
    return out


def make_svg(acc: dict) -> str:
    """단계별 정답률 막대 SVG — 진한 막대=정답률, 옅은 연장=partial 0.5 가중분."""
    w, h, pad, bar_w, gap = 560, 300, 48, 90, 32
    chart_h = h - pad * 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif">',
        f'<text x="{w/2}" y="24" text-anchor="middle" font-size="15" font-weight="bold">단계별 멀티홉 정답률</text>',
    ]
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):  # 눈금
        y = pad + chart_h * (1 - frac)
        parts.append(f'<line x1="{pad}" y1="{y}" x2="{w-16}" y2="{y}" stroke="#ddd"/>')
        parts.append(f'<text x="{pad-6}" y="{y+4}" text-anchor="end" font-size="10" fill="#666">{frac:.0%}</text>')
    x = pad + 24
    for bot in BOTS:
        a = acc[bot]["all"]
        if a["accuracy"] is None:
            parts.append(f'<text x="{x + bar_w/2}" y="{h - pad + 18}" text-anchor="middle" font-size="11">{BOT_LABEL[bot]}</text>')
            parts.append(f'<text x="{x + bar_w/2}" y="{pad + chart_h - 8}" text-anchor="middle" font-size="10" fill="#999">n/a</text>')
            x += bar_w + gap
            continue
        acc_h = chart_h * a["accuracy"]
        wgt_h = chart_h * a["weighted"]
        y_acc = pad + chart_h - acc_h
        y_wgt = pad + chart_h - wgt_h
        parts.append(f'<rect x="{x}" y="{y_wgt}" width="{bar_w}" height="{wgt_h - acc_h}" fill="{BAR_COLOR[bot]}" opacity="0.35"/>')
        parts.append(f'<rect x="{x}" y="{y_acc}" width="{bar_w}" height="{acc_h}" fill="{BAR_COLOR[bot]}"/>')
        parts.append(f'<text x="{x + bar_w/2}" y="{y_wgt - 6}" text-anchor="middle" font-size="12" font-weight="bold">{a["accuracy"]:.0%}</text>')
        parts.append(f'<text x="{x + bar_w/2}" y="{h - pad + 18}" text-anchor="middle" font-size="11">{BOT_LABEL[bot]}</text>')
        x += bar_w + gap
    parts.append(f'<text x="{w-16}" y="{h-6}" text-anchor="end" font-size="9" fill="#888">진한 막대=정답률 · 옅은 연장=부분정답 0.5 가중</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def esc(text: str) -> str:
    """Markdown 표 셀 이스케이프 — 자유 텍스트의 |·개행이 표를 깨지 않게 (리뷰 반영)."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def sample_judgments(items: list[dict], n: int = 20) -> list[tuple[dict, str, dict]]:
    """판정 표본 — 봇·판정 조합을 고루 (OQ-A 방침: 사용자 검토용)."""
    buckets: dict[tuple, list] = {}
    for item in items:
        for bot in BOTS:
            v = (item.get("verdicts") or {}).get(bot)
            if isinstance(v, dict) and v.get("verdict"):
                buckets.setdefault((bot, v["verdict"]), []).append((item, bot, v))
    picked, i = [], 0
    keys = sorted(buckets)
    while len(picked) < n and any(buckets.values()):
        k = keys[i % len(keys)]
        if buckets[k]:
            picked.append(buckets[k].pop(0))
        i += 1
        if i > n * len(keys):
            break
    return picked[:n]


def main() -> int:
    run_id = find_run(sys.argv)
    if run_id is None:
        print("❌ metrics+judgments 쌍이 있는 run이 없습니다", file=sys.stderr)
        return 1
    loaded = load(run_id)
    if loaded is None:
        return 1
    metrics, judgments = loaded
    items = judgments["items"]
    # 유형(type)·질문·gold는 judge-input에서 조인 (judgments는 판정만 담음)
    ji_path = RESULTS_DIR / f"judge-input-{run_id}.json"
    join = {}
    if ji_path.is_file():
        join = {i["id"]: i for i in json.loads(ji_path.read_text(encoding="utf-8"))["items"]}
    for item in items:
        item.setdefault("type", join.get(item["id"], {}).get("type", "?"))
    acc = accuracy(items)

    svg_name = f"accuracy-{run_id}.svg"
    svg_tmp = RESULTS_DIR / f"accuracy-{run_id}.svg.tmp"
    svg_tmp.write_text(make_svg(acc), encoding="utf-8")
    svg_tmp.rename(RESULTS_DIR / svg_name)  # 원자 저장 규약 통일 (리뷰 반영)

    warn = []
    if metrics.get("partial_source"):
        warn.append("⚠ 이 리포트는 **중단된(partial) 수집** 기준이다 — 전체 200문항 결과가 아님.")
    if metrics.get("uneven_comparison"):
        warn.append("⚠ 봇별 정상 응답 수가 달라 지표의 비교 기준 문항 집합이 서로 다르다.")
    if judgments.get("pilot"):
        warn.append("⚠ 파일럿 채점(부분 문항) 기준이다.")
    if metrics.get("questions") != len(items):
        warn.append(f"⚠ **모집단 불일치**: 지표는 {metrics.get('questions')}문항, 정답률은 {len(items)}문항 기준 — 같은 행이라도 표본이 다르다.")
    if not join:
        warn.append("⚠ judge-input 파일이 없어 유형 분해·표본의 질문 원문이 누락된다.")

    lines = [
        f"# 비교 리포트 — run {run_id}",
        "",
        f"- 문항: {len(items)}건 · 채점: {judgments.get('judge')} (rubric {judgments.get('rubric_version')})",
        f"- 수집 원본: {metrics.get('source')}",
        *warn,
        "",
        "## 1. 단계별 종합 비교 (4지표)",
        "",
        "| 단계 | 정답률 | (가중) | recall(doc) | latency 중앙(ms) | tokens(in/out 평균) | 미응답 |",
        "|---|---|---|---|---|---|---|",
    ]
    for bot in BOTS:
        a = acc[bot]["all"]
        m = metrics["bots"][bot]
        r = m.get("recall") or {}
        rec = f"{r['doc_recall_mean']:.0%}" if r.get("doc_recall_mean") is not None else "(제외)"
        acc_s = f"{a['accuracy']:.0%}" if a["accuracy"] is not None else "-"
        wgt_s = f"{a['weighted']:.0%}" if a["weighted"] is not None else "-"
        med = m["latency_ms"]["median"]
        ti, to = m["tokens_prompt"]["mean"], m["tokens_completion"]["mean"]
        lines.append(
            f"| {BOT_LABEL[bot]} | **{acc_s}** | {wgt_s} | {rec} | {'-' if med is None else med} | "
            f"{'-' if ti is None else ti}/{'-' if to is None else to} | {a['no_answer']} |"
        )
    lines += [
        "",
        f"![단계별 정답률]({svg_name})",
        "",
        "## 2. 질문 유형별 정답률 (bridge/comparison)",
        "",
        "| 단계 | bridge | comparison |",
        "|---|---|---|",
    ]
    for bot in BOTS:
        bt = acc[bot]["by_type"]
        cells = []
        for t in ("bridge", "comparison"):
            a = bt.get(t)
            cells.append(f"{a['accuracy']:.0%} (n={a['graded']})" if a and a["accuracy"] is not None else "-")
        lines.append(f"| {BOT_LABEL[bot]} | {cells[0]} | {cells[1]} |")

    lines += [
        "",
        "## 3. 해석 주석",
        "",
        "- **NFR-5 (모델 한국어 제약)**: 평가 대상 llama3.1:8b는 한국어 특화 모델이 아니다. 절대 정답률은 이 제약 아래의 수치이며,",
        "  본 실험의 결론은 **절대값이 아니라 단계 간 상대 비교**에서 읽어야 한다.",
        "- recall 모집단은 봉투 references(전 라운드 합집합, AD-4) — LangGraph는 재검색 포함이라 유리할 수 있으며 그것이 비교 포인트다.",
        "- 정답률 분모에서 미응답(no_answer, 인프라 실패)은 제외했다.",
        "- gold는 한국어 정답 스팬(Epic 1 결정) — 채점은 의미 동일성 기준(rubric v1).",
        "- '(가중)' = correct + 0.5×partial 비율 [ASSUMPTION — partial의 가치를 절반으로 본 가정].",
        "",
        "## 4. 판정 표본 (신뢰도 검토용 — OQ-A 방침)",
        "",
        "루브릭 v1의 판정 20건 표본(봇·판정 층화). 이견이 다수면 루브릭 v2 + 재채점.",
        "",
        "| 질문 | 봇 | gold | 판정 | 근거 |",
        "|---|---|---|---|---|",
    ]
    for item, bot, v in sample_judgments(items):
        q = join.get(item["id"], {})
        lines.append(f"| {esc(q.get('question', item['id'])[:35])}… | {bot} | {esc(q.get('gold', '?'))} | {v['verdict']} | {esc(v.get('reason', '')[:45])} |")

    out = RESULTS_DIR / f"report-{run_id}.md"
    tmp = out.with_suffix(".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tmp.rename(out)
    print(f"리포트 생성: {out}\n그래프: {RESULTS_DIR / svg_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
