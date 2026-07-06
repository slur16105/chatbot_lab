-- Story 1.4 — Supabase 문서 창고 스키마 (아키텍처 AD-3)
--
-- 적용 방법 (둘 중 하나):
--   1) Supabase SQL Editor에 이 파일 내용을 붙여넣고 Run
--   2) supabase MCP apply_migration 으로 적용 (개발 시 사용한 경로)
--
-- 불변식 (AD-3 가드레일):
--   - 임베딩 차원은 1024 (bge-m3). 기본 예제의 1536이 아님.
--   - 거리 연산자는 코사인(<=>). (인덱스는 이 규모에서 생성하지 않으므로 opclass 지정도 없음.
--     훗날 HNSW를 추가한다면 vector_cosine_ops 로 연산자와 일치시켜야 한다.)
--   - metadata 키는 {doc_id, title} 로 고정.
--   - bigint id 는 내부용. 리트리버·평가에는 metadata.doc_id 를 문서 식별자로 쓴다.
--   - HNSW 인덱스는 생성하지 않는다 (문서 1,996건 규모, AD-3 Deferred).
--   - 이 스키마에 대한 유일한 쓰기 경로는 shared/indexing/index_documents.py 이다.

-- pgvector 확장 (재실행 안전)
create extension if not exists vector;

-- 문서 테이블
create table if not exists documents (
    id        bigint generated always as identity primary key,
    content   text        not null,
    metadata  jsonb       not null default '{}'::jsonb,
    embedding vector(1024) not null,
    -- metadata.doc_id 를 실제 컬럼으로 승격해 유일성을 DB 차원에서 강제.
    -- 인덱싱 스크립트의 멱등 upsert(on_conflict=doc_id) 대상이 된다.
    doc_id    text generated always as (metadata ->> 'doc_id') stored,
    constraint documents_doc_id_key unique (doc_id)
);

-- 한국어 질의 → 코사인 유사도 상위 k 문단 반환.
-- 반환 컬럼은 Supabase/LangChain 표준 시그니처(id, content, metadata, similarity)에 맞춘다.
-- 소비자(리트리버)는 metadata->>'doc_id' 를 문서 식별자로 사용한다.
-- search_path 를 빈 값으로 고정한다(Supabase security linter 0011). 이 경우 모든 객체를
-- 스키마로 한정해야 하므로 테이블은 public.documents, vector 연산자는 operator(public.<=>) 로 쓴다.
create or replace function match_documents(
    query_embedding vector(1024),
    match_count int default 4,
    filter jsonb default '{}'::jsonb
) returns table (
    id         bigint,
    content    text,
    metadata   jsonb,
    similarity float
)
language plpgsql
set search_path = ''
as $$
begin
    return query
    select
        d.id,
        d.content,
        d.metadata,
        1 - (d.embedding operator(public.<=>) query_embedding) as similarity
    from public.documents d
    where d.metadata @> filter
    order by d.embedding operator(public.<=>) query_embedding
    limit match_count;
end;
$$;
