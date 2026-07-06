---
baseline_commit: a1ca1a579eacd76e031f3509d80c0ebb06611cef
---

# Story 1.4: Supabase 문서 창고 생성과 인덱싱

Status: done

## Story

As a 제작자,
I want 번역된 문서가 Supabase 벡터 창고에 인덱싱되어 검색 가능하기를,
So that RAG 챗봇 3종이 같은 창고에서 공정하게 검색한다.

## Acceptance Criteria

1. **Given** docs_ko.json과 Supabase 프로젝트(.env 연결) **When** `documents` 테이블·`match_documents` 함수 생성 SQL과 인덱싱 스크립트를 실행하면 **Then** AD-3 스키마(embedding vector(1024), metadata {doc_id,title}, cosine)로 전 문서가 1회 삽입된다
2. **And** 인덱싱 스크립트가 유일한 쓰기 경로이며 재실행 시 중복 삽입되지 않는다(멱등)
3. **And** 한국어 질의 스모크 테스트에서 match_documents가 관련 문단을 doc_id와 함께 상위 k=4로 반환한다
4. **And** HNSW 인덱스는 생성하지 않는다 (AD-3 Deferred)

## Tasks / Subtasks

- [x] Task 0: .env 연결 확인 (check_env) + Ollama bge-m3 동작 확인
- [x] Task 1: 스키마 SQL `shared/db/schema.sql` — pgvector 확장, documents 테이블(id bigint PK, content text, metadata jsonb, embedding vector(1024)), match_documents(query_embedding, match_count, filter) 함수(cosine <=>)
- [x] Task 2: **임베딩 실습 — 사용자와 함께**: 문장 1개→벡터 1,024개 확인, 유사 문장 vs 무관 문장의 코사인 유사도 비교
- [x] Task 3: 인덱싱 스크립트 `shared/indexing/index_documents.py` — bge-m3 임베딩 생성→배치 삽입, 멱등(기존 doc_id 스킵 또는 전체 재구축 모드), 진행률 표시, 실패 시 exit 1
- [x] Task 4: 스모크 테스트 — 한국어 질의로 match_documents 호출, 관련 문단 상위 4개 반환 확인 (데이터 투어 질문 재활용)
- [x] Task 5: README 인덱싱 절차 기록

### Review Findings (2026-07-06)

- [x] [Review][Patch] match_documents 함수 search_path 미고정 (Supabase advisor `function_search_path_mutable` WARN) [shared/db/schema.sql] — `set search_path = ''` + public.documents·operator(public.<=>) 한정. 어드바이저 재확인 시 WARN 소멸.
- [x] [Review][Patch] --rebuild가 삽입 전 전체 삭제 → 중단 시 창고가 비거나 부분 적재로 남음 [shared/indexing/index_documents.py] — 비파괴 재구축으로 전환(전량 upsert 후 고아행만 삭제). rebuild 재실행 검증 통과.
- [x] [Review][Patch] fetch_existing_doc_ids 페이지네이션 조기 종료 가능 [shared/indexing/index_documents.py] — 고정 PAGE 대신 실제 반환 수만큼 전진, 빈 응답에서만 종료.
- [x] [Review][Patch] todo의 doc_id 미중복 제거 → 불투명 upsert 오류 [shared/indexing/index_documents.py] — 소스 중복 doc_id를 Counter로 선검사해 명확한 메시지로 exit 1.
- [x] [Review][Patch] 빈 소스(docs 0건) 가드 없음 [shared/indexing/index_documents.py] — total==0 이면 명시적 실패.
- [x] [Review][Patch] 실패 경로에서 진행 위치·적재 건수 미출력 [shared/indexing/index_documents.py] — except에서 "적재 N건 시점" 출력.
- [x] [Review][Patch] 증분 모드가 내용 변경된 기존 doc_id를 갱신하지 않음 [shared/indexing/index_documents.py] — 재번역 시 --rebuild 필요를 docstring·README·증분 완료 메시지에 명시.
- [x] [Review][Patch] 스키마 주석의 opclass 언급이 (없는) 인덱스를 가리킴 [shared/db/schema.sql] — 주석 정정.
- [x] [Review][Defer] extension_in_public advisor — vector 확장이 public 스키마에 설치됨(WARN). 다른 스키마 이동은 타입·연산자 한정 파급 커 학습 단계 보류 [shared/db/schema.sql] — deferred, pre-existing
- [x] [Review][Defer] 최종 건수 게이트가 "정확히 N행"을 요구 → 소스 축소·외부행 유입 시 오탐 가능(현재 고정 1,996건 데이터셋에선 무해) [shared/indexing/index_documents.py] — deferred, pre-existing

## Dev Notes

- **AD-3 가드레일**: 쓰기는 이 스크립트만. 프레임워크 자체 테이블 생성 금지. metadata 키 {doc_id, title} 고정. bigint id는 외부 노출 금지 — 리트리버는 metadata.doc_id 반환. HNSW 생략(1,996건).
- **addendum §5 주의점**: 차원 1024 명시(기본 예제 1536 아님), 연산자 <=> + vector_cosine_ops 일치, match_documents는 Supabase SQL Editor로 생성(테이블·함수 SQL은 사용자가 실행하거나 supabase 클라이언트 rpc로 — SQL Editor 경로가 단순).
- **임베딩 호출**: ollama 파이썬 클라이언트 `ollama.embed(model='bge-m3', input=[...])` — OLLAMA_HOST는 shared settings 로더 경유(AD-7).
- **supabase 클라이언트**: `client.table('documents').upsert/insert`, 조회는 `client.rpc('match_documents', {...})`.
- 배치 크기: 임베딩 32건/호출, 삽입 100행/호출 [ASSUMPTION — 실측 후 조정].
- 이전 학습: 실패 경로 exit 1, 진행률 간결 출력, 정확 핀(신규 의존성 없음 — ollama·supabase 이미 설치).

### References

- [Source: epics.md#Story 1.4 / ARCHITECTURE-SPINE.md#AD-3, AD-7 / addendum §5]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 대상 프로젝트: Supabase `chatbot-lab` (ref `pcsclicwmycvskswevde`, ap-northeast-2). `.env` SUPABASE_URL 40자와 일치 확인.
- 스키마는 supabase MCP `apply_migration`(name: `story_1_4_documents_schema`)으로 적용. 대안 경로(SQL Editor 붙여넣기)는 `shared/db/schema.sql`·README에 명시.
- 적재 소요: 1,996건 전량 약 80초(bge-m3 CPU, 임베딩 32/호출·삽입 100/호출).
- upsert 멱등성 프로브: 동일 doc_id 2회 upsert → 행 1개·내용 갱신 확인 후 정리.

### Completion Notes List

- **AC-1 충족**: AD-3 스키마(embedding vector(1024), metadata {doc_id,title}, cosine `<=>`)로 전 문서 1,996건 1회 적재. 최종 건수 1996/1996 일치.
- **AC-2 충족**: 인덱싱 스크립트가 유일한 쓰기 경로. 재실행 시 증분 모드가 기존 1,996건을 전부 건너뜀(0건 삽입), doc_id 유일 제약 upsert로 중복 불가.
- **AC-3 충족**: 데이터 투어 질문 10건 전부 상위 4개를 doc_id와 함께 정렬 반환. 정답 근거 문서도 10/10 상위 4위 안 포함(참고 지표, 하드 게이트는 기계적 정합성).
- **AC-4 충족**: HNSW 인덱스 미생성(1,996건 규모, AD-3 Deferred).
- **doc_id 유일성 설계**: `metadata->>'doc_id'`를 STORED 생성 컬럼 `doc_id`로 승격 + 유일 제약. DB 차원에서 중복을 막고 `on_conflict=doc_id` upsert를 가능케 함. bigint id는 내부용, 리트리버·평가는 metadata.doc_id 사용.
- **보안(RLS) — 현재 구조에선 조치 불필요, 기록용**: `documents` 테이블 RLS 비활성(Supabase advisor `rls_disabled`, critical). 이 프로젝트는 브라우저 → 챗봇 서버 → 창고 구조라 창고 접근은 항상 서버 전용 시크릿 키(RLS 우회 마스터키, 외부 미노출)로만 이뤄짐 → **RLS 없이도 안전**. 계획된 아키텍처에서 공개 키 브라우저 직접 접근은 없음.
  - 자동 적용하지 않음: 정책 없이 RLS만 켜면 전 접근이 차단되어 인덱싱·검색이 멈춤(경고만 보고 켜면 오히려 고장). 사용자 결정 사항.
  - 켜야 하는 유일한 경우: 훗날 챗봇 서버를 우회해 브라우저가 anon 키로 Supabase를 직접 읽도록 설계를 바꿀 때. 그땐 RLS + 읽기 전용 정책 필수. (현재 계획엔 없음.)
- **테스트 관례**: 프로젝트는 pytest가 아닌 실행형 검증 스크립트를 씀(Story 1.1~1.3 동일). 본 스토리 검증은 `smoke_test.py` + 멱등성 프로브가 담당.

### File List

- `shared/db/schema.sql` (신규) — pgvector 확장, documents 테이블(생성 컬럼 doc_id + 유일 제약), match_documents 함수
- `shared/indexing/embedding_demo.py` (신규) — Task 2 학습용 임베딩·유사도 데모(창고 미기록)
- `shared/indexing/index_documents.py` (신규) — 인덱싱 파이프라인(증분/--rebuild, 멱등 upsert, 건수 검증)
- `shared/indexing/smoke_test.py` (신규) — 한국어 질의 match_documents 스모크 테스트
- `README.md` (수정) — "인덱싱" 절차 추가, .env Supabase 안내 갱신
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정) — 1-4 상태 전이
- Supabase migration `story_1_4_documents_schema` (원격 DDL, repo 외부)

## Change Log

- 2026-07-06: Story 1.4 구현 완료 — 스키마·인덱싱·스모크 테스트. 문서 1,996건 적재, 멱등·스모크 검증 통과. Status → review.
- 2026-07-06: 코드 리뷰 반영 — patch 8건 적용(함수 search_path 고정으로 보안 WARN 해소, 비파괴 --rebuild, 견고한 페이지네이션, 소스 중복/빈 소스 가드, 실패 진단 출력, 재번역 안내, 주석 정정), defer 2건 기록. 증분·rebuild·스모크 재검증 통과. Status → done.
