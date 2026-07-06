"""HotpotQA 서브셋 추출 (Story 1.2, FR-1 / AD-9).

실행: uv run python -m shared.data_prep.extract_hotpotqa

- HF parquet(distractor/validation, 7,405건)에서 200문항을 type 비율 층화로 샘플링
- 질문 → shared/data/hotpotqa_en.json (AD-9 스키마 + type 필드)
- 문단 → shared/data/docs_en.json (doc_id=위키 title, 전 질문 중복 제거)
- 원본 parquet은 shared/data/raw/에 1회 캐시 (gitignore)
- seed 고정 + id 정렬로 재실행 시 동일 결과 (NFR-2)

종료 코드: 0 = 정상 / 1 = 무결성 검증 실패.
"""

import json
import random
import sys
import urllib.request
from pathlib import Path

import pandas as pd

SEED = 42
N_QUESTIONS = 200
PARQUET_URL = (
    "https://huggingface.co/datasets/hotpotqa/hotpot_qa"
    "/resolve/main/distractor/validation-00000-of-00001.parquet"
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_PATH = DATA_DIR / "raw" / "hotpot_validation.parquet"
QUESTIONS_PATH = DATA_DIR / "hotpotqa_en.json"
DOCS_PATH = DATA_DIR / "docs_en.json"

VALID_DIFFICULTY = {"easy", "medium", "hard"}


def download_raw() -> Path:
    if RAW_PATH.exists():
        print(f"캐시 사용: {RAW_PATH}")
        return RAW_PATH
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"다운로드 중 (~27MB): {PARQUET_URL}")
    urllib.request.urlretrieve(PARQUET_URL, RAW_PATH)
    print(f"저장: {RAW_PATH} ({RAW_PATH.stat().st_size / 1e6:.1f}MB)")
    return RAW_PATH


def stratified_sample(df: pd.DataFrame) -> pd.DataFrame:
    """type(bridge/comparison) 비율을 유지하며 N_QUESTIONS건 샘플링."""
    rng = random.Random(SEED)
    parts = []
    counts = df["type"].value_counts(normalize=True)
    remaining = N_QUESTIONS
    types = sorted(counts.index)
    for i, t in enumerate(types):
        n = remaining if i == len(types) - 1 else round(N_QUESTIONS * counts[t])
        pool = sorted(df[df["type"] == t]["id"].tolist())
        picked = rng.sample(pool, n)
        parts.append(df[df["id"].isin(picked)])
        remaining -= n
    out = pd.concat(parts).sort_values("id").reset_index(drop=True)
    return out


def build_records(sample: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    questions: list[dict] = []
    docs: dict[str, dict] = {}  # doc_id(title) → record, 삽입 순서 유지

    for row in sample.itertuples():
        sf = row.supporting_facts  # {"title": [...], "sent_id": [...]}
        ctx = row.context          # {"title": [10], "sentences": [[...]×10]}
        supporting_titles = sorted(set(sf["title"]))

        questions.append({
            "id": row.id,
            "question": row.question,
            "answer": row.answer,
            "supporting_doc_ids": supporting_titles,
            "difficulty": row.level,
            "type": row.type,
        })

        for title, sentences in zip(ctx["title"], ctx["sentences"]):
            if title not in docs:
                docs[title] = {
                    "doc_id": title,
                    "title": title,
                    "content": "".join(sentences).strip(),
                }

    return questions, list(docs.values())


def validate(questions: list[dict], docs: list[dict]) -> list[str]:
    errors: list[str] = []
    if len(questions) != N_QUESTIONS:
        errors.append(f"질문 수 {len(questions)} != {N_QUESTIONS}")
    doc_ids = {d["doc_id"] for d in docs}
    for q in questions:
        missing = [t for t in q["supporting_doc_ids"] if t not in doc_ids]
        if missing:
            errors.append(f"질문 {q['id']}: 근거 문서 누락 {missing}")
        if q["difficulty"] not in VALID_DIFFICULTY:
            errors.append(f"질문 {q['id']}: difficulty 값 이상 '{q['difficulty']}'")
        if not q["answer"]:
            errors.append(f"질문 {q['id']}: answer 비어 있음")
    if len(doc_ids) != len(docs):
        errors.append("docs에 doc_id 중복 존재")
    return errors


def main() -> int:
    df = pd.read_parquet(download_raw())
    print(f"원본: {len(df)}건 (type: {dict(df['type'].value_counts())})")

    sample = stratified_sample(df)
    questions, docs = build_records(sample)

    errors = validate(questions, docs)
    if errors:
        for e in errors:
            print(f"❌ {e}")
        return 1

    QUESTIONS_PATH.write_text(json.dumps(questions, ensure_ascii=False, indent=1))
    DOCS_PATH.write_text(json.dumps(docs, ensure_ascii=False, indent=1))

    types = pd.Series([q["type"] for q in questions]).value_counts()
    print(f"질문 {len(questions)}건 저장 → {QUESTIONS_PATH.name} (type: {dict(types)})")
    print(f"문단 {len(docs)}건 저장 → {DOCS_PATH.name} (중복 제거 후)")
    print("무결성 검증 통과 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
