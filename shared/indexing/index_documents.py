"""문서 인덱싱 — 번역 문서를 Supabase 벡터 창고에 적재 (Story 1.4, AD-3).

실행:
  uv run python -m shared.indexing.index_documents            # 증분: 빠진 문서만 채움
  uv run python -m shared.indexing.index_documents --rebuild  # 재구축: 전량 재임베딩 + 고아행 제거

동작:
  docs_ko.json 의 각 문단을 bge-m3 로 1024차원 벡터로 만들어 documents 테이블에 적재한다.
  - 이 스크립트가 창고에 대한 '유일한 쓰기 경로'다 (AD-3). 프레임워크가 테이블을 만들게 두지 않는다.
  - 멱등: 재실행해도 중복 삽입되지 않는다.
      · 기본(증분)  — 이미 있는 doc_id 는 건너뛴다. 중단된 적재를 이어서 채울 때 유용.
                     ⚠️ 기존 doc_id 의 '내용'이 바뀐 경우(재번역 등)는 갱신하지 않는다 → 이때는 --rebuild 를 쓴다.
      · --rebuild   — 전 문서를 다시 임베딩해 upsert(내용·벡터 갱신)한 뒤,
                     현재 소스에 없는 doc_id(고아행)만 삭제한다. 삭제를 먼저 하지 않으므로
                     중간에 실패해도 창고가 비지 않는다(구 데이터가 남아 검색은 계속 동작).
    삽입은 doc_id 유일 제약에 대한 upsert 라 어느 경로든 중복 행이 생기지 않는다.
  - metadata 는 {doc_id, title} 로 고정. bigint id 는 내부용이며 노출하지 않는다.

종료 코드: 0 = 전 문서 적재 확인 / 1 = 실패(설정 누락·소스 이상·적재 오류·건수 불일치).
"""

import json
import sys
from collections import Counter
from pathlib import Path

import ollama
from supabase import create_client

from shared.config.settings import get_settings

DATA = Path(__file__).resolve().parents[1] / "data" / "docs_ko.json"
EMBED_MODEL = "bge-m3"
EMBED_BATCH = 32   # 임베딩 1회 호출당 문장 수
INSERT_BATCH = 100  # 삽입 1회 호출당 행 수
PAGE = 1000         # 조회 페이지 크기


def chunks(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def fetch_existing_doc_ids(client) -> set[str]:
    """이미 적재된 doc_id 집합. 서버 페이지 상한이 PAGE보다 작아도 안전하게 전량 순회."""
    existing: set[str] = set()
    start = 0
    while True:
        rows = client.table("documents").select("doc_id").range(start, start + PAGE - 1).execute().data
        if not rows:
            break
        existing.update(r["doc_id"] for r in rows if r.get("doc_id"))
        start += len(rows)  # 고정 PAGE가 아니라 실제 반환 수만큼 전진 (max_rows 하향 설정에도 견고)
    return existing


def upsert_rows(client, ollama_client, todo: list[dict], done: int, target: int) -> int:
    """todo 문서를 임베딩→upsert. 누적 적재 수를 반환. 진행률을 출력한다."""
    buffer: list[dict] = []
    for batch in chunks(todo, EMBED_BATCH):
        texts = [d["content"] for d in batch]
        embs = ollama_client.embed(model=EMBED_MODEL, input=texts)["embeddings"]
        if len(embs) != len(batch):
            raise RuntimeError(f"임베딩 개수 불일치: 입력 {len(batch)} vs 출력 {len(embs)}")
        for d, emb in zip(batch, embs):
            if len(emb) != 1024:
                raise RuntimeError(f"임베딩 차원 이상: {d['doc_id']} → {len(emb)} (1024 기대)")
            buffer.append(
                {
                    "content": d["content"],
                    "metadata": {"doc_id": d["doc_id"], "title": d["title"]},
                    "embedding": emb,
                }
            )
        while len(buffer) >= INSERT_BATCH:
            flush, buffer = buffer[:INSERT_BATCH], buffer[INSERT_BATCH:]
            client.table("documents").upsert(flush, on_conflict="doc_id").execute()
            done += len(flush)
            print(f"  적재 {done}/{target}")
    if buffer:
        client.table("documents").upsert(buffer, on_conflict="doc_id").execute()
        done += len(buffer)
        print(f"  적재 {done}/{target}")
    return done


def main() -> int:
    rebuild = "--rebuild" in sys.argv[1:]
    s = get_settings()

    if not s.supabase_url or not s.supabase_key:
        print("❌ SUPABASE_URL/KEY 미설정 — .env를 확인하세요", file=sys.stderr)
        return 1

    docs = json.loads(DATA.read_text(encoding="utf-8"))
    total = len(docs)
    if total == 0:
        print(f"❌ 소스 문서가 0건입니다: {DATA} — 데이터 준비 단계를 먼저 실행하세요", file=sys.stderr)
        return 1

    # 소스 무결성: doc_id 중복이 있으면 upsert 배치에서 불투명하게 실패하므로 미리 명확히 차단
    dup = [doc_id for doc_id, n in Counter(d["doc_id"] for d in docs).items() if n > 1]
    if dup:
        print(f"❌ 소스에 중복 doc_id {len(dup)}건: {dup[:5]}{' ...' if len(dup) > 5 else ''} — 인덱싱 불가", file=sys.stderr)
        return 1

    print(f"문서 {total}건 로드 — 모드: {'전체 재구축' if rebuild else '증분'}")

    client = create_client(s.supabase_url, s.supabase_key)
    ollama_client = ollama.Client(host=s.ollama_host)

    done = 0
    try:
        if rebuild:
            # 삭제 먼저 하지 않는다: 전량 upsert 로 갱신한 뒤, 소스에 없는 고아행만 제거.
            done = upsert_rows(client, ollama_client, docs, done, total)
            current_ids = {d["doc_id"] for d in docs}
            orphans = fetch_existing_doc_ids(client) - current_ids
            if orphans:
                for batch in chunks(sorted(orphans), INSERT_BATCH):
                    client.table("documents").delete().in_("doc_id", batch).execute()
                print(f"소스에 없는 고아행 {len(orphans)}건 삭제")
        else:
            existing = fetch_existing_doc_ids(client)
            todo = [d for d in docs if d["doc_id"] not in existing]
            print(f"이미 적재됨 {len(existing)}건 → 이번에 채울 문서 {len(todo)}건")
            if not todo:
                print("채울 문서 없음 — 이미 최신 상태 (기존 doc_id의 내용을 갱신하려면 --rebuild)")
            else:
                done = upsert_rows(client, ollama_client, todo, done, len(todo))

        # 최종 건수 검증 — 전 문서가 창고에 있는지 확인
        count = client.table("documents").select("id", count="exact").limit(1).execute().count
        print(f"창고 내 문서 총 {count}건 (기대 {total}건)")
        if count != total:
            print(f"❌ 건수 불일치: 창고 {count} vs 기대 {total}", file=sys.stderr)
            return 1
    except Exception as e:  # noqa: BLE001 — 어떤 실패든 exit 1 로 수렴 (AD 이전 학습)
        print(f"❌ 인덱싱 실패(적재 {done}건 시점): {e}", file=sys.stderr)
        return 1

    print("인덱싱 완료 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
