"""번역 데이터 검증 (Story 1.3 AC-2, AD-9 answer-span 불변식) — 리뷰 반영 강화판.

실행: uv run python -m shared.data_prep.validate_translation

검사 항목:
- 스키마 필드 존재 (누락 시 크래시가 아닌 위반 보고)
- 질문 id 집합 = 영어본, 중복 없음 / 문서 doc_id 리스트 수준 중복 없음·집합 = 영어본
- supporting_doc_ids 실존 (누락은 span 위반과 구분해 보고)
- answer-span: 정답(NFC 정규화)이 supporting 문서 번역본에 부분 문자열로 존재
  (예/아니오 계열 답변은 면제 — 실질 검사 대상과 면제 건수를 구분 출력)
- 문서 번역 여부: 한국어 미포함 문서는 "내용=제목"(번역 불가능한 고유명사 전용 문서)만 허용
- sample_questions.json: 건수·id 실존·질문 텍스트 일치

종료 코드: 0 = 통과 / 1 = 위반 존재 (위반 목록 stderr).
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
YESNO = {"예", "아니오", "아니요", "네"}
Q_FIELDS = {"id", "question", "answer", "supporting_doc_ids", "difficulty"}
D_FIELDS = {"doc_id", "title", "content"}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def has_korean(s: str) -> bool:
    return bool(re.search(r"[가-힣]", s))


def main() -> int:
    qs = json.loads((DATA / "hotpotqa_ko.json").read_text(encoding="utf-8"))
    docs = json.loads((DATA / "docs_ko.json").read_text(encoding="utf-8"))
    en_qs = json.loads((DATA / "hotpotqa_en.json").read_text(encoding="utf-8"))
    en_docs = json.loads((DATA / "docs_en.json").read_text(encoding="utf-8"))
    samples = json.loads((DATA / "sample_questions.json").read_text(encoding="utf-8"))

    errors: list[str] = []

    # 스키마 필드
    for i, q in enumerate(qs):
        missing = Q_FIELDS - set(q)
        if missing:
            errors.append(f"질문[{i}] 필드 누락: {missing}")
    for i, d in enumerate(docs):
        missing = D_FIELDS - set(d)
        if missing:
            errors.append(f"문서[{i}] 필드 누락: {missing}")
    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1

    # id 무결성 (질문·문서 모두 리스트 수준)
    q_ids = [q["id"] for q in qs]
    if len(set(q_ids)) != len(q_ids):
        errors.append("질문 id 중복 존재")
    if set(q_ids) != {q["id"] for q in en_qs}:
        errors.append("질문 id 집합이 영어본과 다름")
    d_ids = [d["doc_id"] for d in docs]
    if len(set(d_ids)) != len(d_ids):
        errors.append("문서 doc_id 중복 존재")
    if set(d_ids) != {d["doc_id"] for d in en_docs}:
        errors.append("문서 doc_id 집합이 영어본과 다름")

    dmap = {d["doc_id"]: nfc(d["content"]) for d in docs}

    # answer-span + 질문 한국어
    span_checked = span_exempt = 0
    for q in qs:
        ans = nfc(q["answer"].strip())
        if not ans:
            errors.append(f"{q['id']}: answer 비어 있음")
            continue
        if not has_korean(q["question"]):
            errors.append(f"{q['id']}: 질문에 한국어 없음")
        missing_docs = [t for t in q["supporting_doc_ids"] if t not in dmap]
        if missing_docs:
            errors.append(f"{q['id']}: supporting 문서 자체가 없음 {missing_docs}")
            continue
        if ans in YESNO:
            span_exempt += 1
            continue
        span_checked += 1
        if not any(ans in dmap[t] for t in q["supporting_doc_ids"]):
            errors.append(f"{q['id']}: answer-span 위반 — '{ans[:40]}'")

    # 문서 번역 여부 (내용=제목인 고유명사 전용 문서만 예외)
    for d in docs:
        if not has_korean(d["content"]) and d["content"].strip() != d["title"].strip():
            errors.append(f"문서 '{d['doc_id']}': 한국어 없음 (번역 누락 의심)")

    # sample_questions
    qmap = {q["id"]: q["question"] for q in qs}
    if len(samples) < 5:
        errors.append(f"sample_questions {len(samples)}건 — 너무 적음")
    for s in samples:
        if s["id"] not in qmap:
            errors.append(f"sample '{s['id']}': hotpotqa_ko에 없는 id")
        elif s["question"] != qmap[s["id"]]:
            errors.append(f"sample '{s['id']}': 질문 텍스트 불일치")

    print(f"질문 {len(qs)}건 / 문서 {len(docs)}건 / span 검사 {span_checked}건 + 예·아니오 면제 {span_exempt}건 / 샘플 {len(samples)}건")
    if errors:
        for e in errors:
            print(f"❌ {e}", file=sys.stderr)
        return 1
    print("번역 검증 전 항목 통과 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
