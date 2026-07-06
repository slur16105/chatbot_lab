"""번역 데이터 검증 (Story 1.3 AC-2, AD-9 answer-span 불변식).

실행: uv run python -m shared.data_prep.validate_translation

검사 항목:
- 스키마·건수 (질문 200, 문서는 영어본과 동일 doc_id 집합)
- answer-span: 정답이 supporting 문서 번역본에 부분 문자열로 존재 (예/아니오 답변은 예외)
- 질문 한국어 포함 여부

종료 코드: 0 = 통과 / 1 = 위반 존재 (위반 목록을 stderr로 출력).
"""

import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
YESNO = {"예", "아니오"}


def main() -> int:
    qs = json.loads((DATA / "hotpotqa_ko.json").read_text(encoding="utf-8"))
    docs = json.loads((DATA / "docs_ko.json").read_text(encoding="utf-8"))
    en_docs = json.loads((DATA / "docs_en.json").read_text(encoding="utf-8"))
    dmap = {d["doc_id"]: d["content"] for d in docs}

    errors: list[str] = []
    if len(qs) != 200:
        errors.append(f"질문 수 {len(qs)} != 200")
    if {d["doc_id"] for d in docs} != {d["doc_id"] for d in en_docs}:
        errors.append("docs_ko의 doc_id 집합이 영어본과 다름")

    span_ok = 0
    for q in qs:
        ans = q["answer"].strip()
        if not ans:
            errors.append(f"{q['id']}: answer 비어 있음")
            continue
        if not re.search(r"[가-힣]", q["question"]):
            errors.append(f"{q['id']}: 질문에 한국어 없음")
        if ans in YESNO:
            span_ok += 1
            continue
        if any(ans in dmap.get(t, "") for t in q["supporting_doc_ids"]):
            span_ok += 1
        else:
            errors.append(f"{q['id']}: answer-span 위반 — '{ans[:40]}'")

    print(f"질문 {len(qs)}건 / 문서 {len(docs)}건 / answer-span 충족 {span_ok}건")
    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print("번역 검증 전 항목 통과 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
