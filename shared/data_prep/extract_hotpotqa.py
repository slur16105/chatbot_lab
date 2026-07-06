"""HotpotQA 서브셋 추출 (Story 1.2, FR-1 / AD-9).

실행: uv run python -m shared.data_prep.extract_hotpotqa

- HF parquet(distractor/validation, 7,405건)에서 200문항을 type 비율 층화로 샘플링
- 질문 → shared/data/hotpotqa_en.json (AD-9 스키마 + type 필드)
- 문단 → shared/data/docs_en.json (doc_id=위키 title, 전 질문 중복 제거)
- 원본 parquet은 shared/data/raw/에 1회 캐시 (gitignore) — 갱신하려면 캐시 파일 삭제 후 재실행
- 업스트림 리비전 고정(REVISION) + seed 고정 + id 정렬로 재실행 시 동일 결과 (NFR-2)

종료 코드: 0 = 정상 / 1 = 무결성 검증 실패.
"""

import json
import random
import sys
from pathlib import Path

import httpx
import pandas as pd

SEED = 42
N_QUESTIONS = 200
# 업스트림 리포 커밋 고정 — main을 쓰면 데이터 갱신 시 재현성(NFR-2)이 깨진다
REVISION = "1908d6afbbead072334abe2965f91bd2709910ab"
PARQUET_URL = (
    "https://huggingface.co/datasets/hotpotqa/hotpot_qa"
    f"/resolve/{REVISION}/distractor/validation-00000-of-00001.parquet"
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_PATH = DATA_DIR / "raw" / "hotpot_validation.parquet"
QUESTIONS_PATH = DATA_DIR / "hotpotqa_en.json"
DOCS_PATH = DATA_DIR / "docs_en.json"

VALID_DIFFICULTY = {"easy", "medium", "hard"}


def err(msg: str) -> None:
    print(f"❌ {msg}", file=sys.stderr)


def download_raw() -> Path:
    if RAW_PATH.exists():
        print(f"캐시 사용: {RAW_PATH} (갱신하려면 이 파일을 지우고 재실행)")
        return RAW_PATH
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = RAW_PATH.with_suffix(".tmp")
    print(f"다운로드 중 (~27MB): {PARQUET_URL}")
    with httpx.stream("GET", PARQUET_URL, follow_redirects=True, timeout=120) as r:
        r.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in r.iter_bytes():
                f.write(chunk)
    tmp.rename(RAW_PATH)  # 완전히 받은 뒤에만 캐시로 승격 — 중단 시 손상 캐시 방지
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
        if not 0 <= n <= len(pool):
            raise ValueError(f"type '{t}' 배분량 {n}이 풀 크기 {len(pool)}를 벗어남 — N_QUESTIONS/데이터 확인 필요")
        picked = rng.sample(pool, n)
        parts.append(df[df["id"].isin(picked)])
        remaining -= n
    return pd.concat(parts).sort_values("id").reset_index(drop=True)


def join_sentences(sentences: list[str]) -> str:
    """문장 사이 공백 정규화 — 원본은 선행 공백이 들쭉날쭉해 그대로 붙이면 문장이 붙는다."""
    return " ".join(s.strip() for s in sentences if s.strip())


def build_records(sample: pd.DataFrame) -> tuple[list[dict], list[dict], int]:
    questions: list[dict] = []
    docs: dict[str, dict] = {}  # doc_id(title) → record, 삽입 순서 유지
    collisions = 0  # 동일 title·상이 content (원본에 실존하는 데이터 이상 — 첫 등장 유지)

    for row in sample.itertuples():
        sf = row.supporting_facts  # {"title": [...], "sent_id": [...]}
        ctx = row.context          # {"title": [10], "sentences": [[...]×10]}
        questions.append({
            "id": row.id,
            "question": row.question,
            "answer": row.answer,
            "supporting_doc_ids": sorted(set(sf["title"])),
            "difficulty": row.level,
            "type": row.type,
        })
        for title, sentences in zip(ctx["title"], ctx["sentences"]):
            content = join_sentences(list(sentences))
            if title in docs:
                if docs[title]["content"] != content:
                    collisions += 1
            else:
                docs[title] = {"doc_id": title, "title": title, "content": content}

    return questions, list(docs.values()), collisions


def validate(questions: list[dict], docs: list[dict]) -> list[str]:
    errors: list[str] = []
    if len(questions) != N_QUESTIONS:
        errors.append(f"질문 수 {len(questions)} != {N_QUESTIONS}")
    ids = [q["id"] for q in questions]
    if len(set(ids)) != len(ids):
        errors.append("질문 id 중복 존재")
    doc_ids = {d["doc_id"] for d in docs}
    for q in questions:
        missing = [t for t in q["supporting_doc_ids"] if t not in doc_ids]
        if missing:
            errors.append(f"질문 {q['id']}: 근거 문서 누락 {missing}")
        if len(q["supporting_doc_ids"]) < 2:
            errors.append(f"질문 {q['id']}: 근거 문서 {len(q['supporting_doc_ids'])}개 — 멀티홉 아님")
        if q["difficulty"] not in VALID_DIFFICULTY:
            errors.append(f"질문 {q['id']}: difficulty 값 이상 '{q['difficulty']}'")
        if not q["answer"].strip():
            errors.append(f"질문 {q['id']}: answer 비어 있음")
    empty_docs = [d["doc_id"] for d in docs if not d["content"]]
    if empty_docs:
        errors.append(f"내용이 빈 문서 {len(empty_docs)}건: {empty_docs[:3]}...")
    return errors


def write_json(path: Path, data: list[dict]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    df = pd.read_parquet(download_raw())
    print(f"원본: {len(df)}건 (type: {df['type'].value_counts().to_dict()})")

    sample = stratified_sample(df)
    questions, docs, collisions = build_records(sample)
    if collisions:
        print(f"⚠️  동일 제목·상이 내용 문서 {collisions}건 — 첫 등장 내용 유지 (원본 데이터 이상)", file=sys.stderr)

    errors = validate(questions, docs)
    if errors:
        for e in errors:
            err(e)
        return 1

    write_json(QUESTIONS_PATH, questions)
    write_json(DOCS_PATH, docs)

    types = pd.Series([q["type"] for q in questions]).value_counts().to_dict()
    print(f"질문 {len(questions)}건 저장 → {QUESTIONS_PATH.name} (type: {types})")
    print(f"문단 {len(docs)}건 저장 → {DOCS_PATH.name} (중복 제거 후)")
    print("무결성 검증 통과 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
