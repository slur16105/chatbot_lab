"""인덱싱 스모크 테스트 (Story 1.4 AC-3).

실행: uv run python -m shared.indexing.smoke_test

무엇을 확인하나:
  데이터 투어 질문(sample_questions.json)을 한국어 그대로 임베딩해
  match_documents(match_count=4) 를 호출하고 —
    · 질의마다 정확히 상위 4개 문단이 doc_id 와 함께 돌아오는지 (기계적 정합성, 하드 게이트)
    · 유사도가 내림차순인지
  또 참고 지표로, 각 질문의 정답 근거 문서(supporting_doc_ids)가 상위 4개 안에 들어오는지
  세어서 출력한다 (멀티홉 질문은 1회 검색으로 못 잡는 게 정상 — 이후 단계 비교의 출발점).

종료 코드: 0 = 기계적 정합성 통과 / 1 = 실패(4개 미반환·doc_id 누락·정렬 위반 등).
"""

import json
import sys
from pathlib import Path

import ollama
from supabase import create_client

from shared.config.settings import get_settings

DATA = Path(__file__).resolve().parents[1] / "data"
K = 4


def main() -> int:
    s = get_settings()
    if not s.supabase_url or not s.supabase_key:
        print("❌ SUPABASE_URL/KEY 미설정", file=sys.stderr)
        return 1

    samples = json.loads((DATA / "sample_questions.json").read_text(encoding="utf-8"))
    qs = json.loads((DATA / "hotpotqa_ko.json").read_text(encoding="utf-8"))
    gold = {q["id"]: set(q["supporting_doc_ids"]) for q in qs}

    client = create_client(s.supabase_url, s.supabase_key)
    ollama_client = ollama.Client(host=s.ollama_host)

    errors: list[str] = []
    gold_hits = 0
    for sample in samples:
        q = sample["question"]
        emb = ollama_client.embed(model="bge-m3", input=[q])["embeddings"][0]
        rows = client.rpc(
            "match_documents", {"query_embedding": emb, "match_count": K}
        ).execute().data

        # 하드 게이트: 4개 반환 · doc_id 존재 · 유사도 내림차순
        if len(rows) != K:
            errors.append(f"'{q[:30]}…': {len(rows)}개 반환 (4 기대)")
            continue
        sims = [r["similarity"] for r in rows]
        if sims != sorted(sims, reverse=True):
            errors.append(f"'{q[:30]}…': 유사도 내림차순 아님")
        doc_ids = [(r.get("metadata") or {}).get("doc_id") for r in rows]
        if not all(doc_ids):
            errors.append(f"'{q[:30]}…': doc_id 누락 {doc_ids}")

        # 참고 지표: 정답 근거 문서가 상위 4개에 들었나
        hit = bool(gold.get(sample["id"], set()) & set(doc_ids))
        gold_hits += hit
        mark = "◎" if hit else "○"
        print(f"{mark} {q}")
        for r in rows:
            did = (r.get("metadata") or {}).get("doc_id")
            print(f"    [{r['similarity']:.3f}] {did}")

    print()
    print(f"질의 {len(samples)}건 · 정답 근거가 상위 {K}에 든 질의 {gold_hits}/{len(samples)}건 (참고 지표)")
    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print("스모크 테스트 통과 ✔ — 한국어 질의로 관련 문단이 doc_id와 함께 상위 4개 반환됨")
    return 0


if __name__ == "__main__":
    sys.exit(main())
