---
baseline_commit: a09a282c74b2b9e533c7d59c7487a0d300be1b3b
---

# Story 2.2: Basic RAG 챗봇 — 검색 1회

Status: done

## Story

As a 제작자,
I want 벡터 검색 1회로 근거를 찾아 답하는 Basic RAG 챗봇을,
So that "검색이 있고 없고"의 차이를 Plain과 비교할 수 있다.

## Acceptance Criteria

1. **Given** Story 1.4의 문서 창고와 Story 2.1의 공통 기반 **When** match_documents를 호출하는 커스텀 리트리버(/shared/db)와 컨텍스트 조립 함수(/shared, 단일)를 만들고 basic-rag-chatbot 앱을 :8002에 띄우면 **Then** 질문 임베딩(bge-m3) → 상위 k=4 검색 → 컨텍스트 삽입 → 응답 흐름이 동작한다 (FR-5)
2. **And** references에 검색된 문단이 doc_id 포함으로 반환된다 (AD-4)
3. **And** 프레임워크 자체 테이블이 생성되지 않고 documents 테이블만 읽는다 (AD-3)
4. **And** supporting 문서가 창고에 있는 질문에 대해 해당 doc_id가 references에 포함되는 스모크 케이스가 통과한다

## Tasks / Subtasks

- [x] Task 0: 준비 확인 — check_env, Ollama(bge-m3·llama3.1:8b), 창고 문서 수 1996 확인 (AC: 1)
- [x] Task 1: 커스텀 리트리버 `shared/db/retriever.py` (AC: 1,2,3)
  - [x] `retrieve(question: str) -> list[Reference]` — bge-m3로 질문 임베딩 → `client.rpc('match_documents', {query_embedding, match_count=TOP_K})` → Reference(doc_id=metadata.doc_id, title, content) 목록
  - [x] doc_id 기준 중복 제거·검색 순서 유지 (AD-4 references 의미론 — 이후 3·4단계도 이 함수 재사용)
  - [x] bigint id 미노출 (AD-3), 읽기 전용 — 쓰기 코드 금지
  - [x] Ollama 임베딩·Supabase 장애 → RetrieverUnavailableError → 앱이 503 매핑 (2.1 리뷰 학습)
- [x] Task 2: 컨텍스트 조립 함수 `shared/context.py` (AC: 1)
  - [x] `build_context(references) -> str` — "### 제목\n내용" 블록 단일 포맷, /shared 1곳 (AD-6)
  - [x] RAG 사용자 프롬프트(`build_rag_prompt` — "문서에 없는 내용은 지어내지 말라" 지시) 단일 정의 — 앱 로컬 프롬프트 없음
- [x] Task 3: basic-rag-chatbot FastAPI 앱 (AC: 1,2)
  - [x] `basic-rag-chatbot/basic_rag_chatbot/main.py` — `POST /ask`: retrieve → build_rag_prompt → shared.llm.chat → 봉투(references 채움, sub_questions=[], iterations=0). :8002, CORS_ORIGINS
  - [x] latency는 핸들러 전 구간(검색+LLM 포함), tokens는 LLM 호출 합산 — 2.1과 동일 방식
  - [x] LLMUnavailableError/RetrieverUnavailableError → 503
- [x] Task 4: 스모크 테스트 `basic-rag-chatbot/smoke_test.py` (AC: 2,4)
  - [x] 검증된 질문 3건(Fifteen·Jenny Bae·La Cava) — **gold doc_id가 references에 포함** 하드 게이트 3/3 통과
  - [x] 봉투 정합·반복 호출(캐시 경로)·빈 질문 422·한국어 답변 — 2.1 패턴 계승
- [x] Task 5: README에 basic-rag 실행 절차 추가 + Plain과의 차이 1줄 설명

### Review Findings (2026-07-06)

- [x] [Review][Patch] num_ctx 명시 [shared/llm.py, shared/config/experiment.py] — NUM_CTX=8192 단일 정의 후 chat options 전달. (High 주장은 최악 실측 5,100토큰 전부 처리로 반증 — 보험 패치)
- [x] [Review][Patch] RPC data None → 500 [shared/db/retriever.py] — `.data or []` 가드.
- [x] [Review][Patch] null값 title/content → 500 [shared/db/retriever.py] — `.get(...) or 기본값` (2.1 교훈 동일 적용).
- [x] [Review][Patch] Supabase 타임아웃 미설정 [shared/db/retriever.py] — ClientOptions(postgrest_client_timeout=TIMEOUT_S) 명시.
- [x] [Review][Patch] embed 이상 응답 → 불투명 500 [shared/db/retriever.py] — embeddings 누락/차원≠1024 검증 후 RetrieverUnavailableError.
- [x] [Review][Patch] 검색 0건 시 무근거 답변 위장 [shared/db/retriever.py] — 0건이면 RetrieverUnavailableError(503).
- [x] [Review][Patch] Ollama 클라이언트 팩토리 중복 [shared/llm.py, shared/db/retriever.py] — get_ollama_client() 공용화, 리트리버 재사용.
- [x] [Review][Patch] 스모크 견고화 [basic-rag-chatbot/smoke_test.py] — 3건 ID 고정, 데이터 드리프트 진단 메시지, 후반 요청 try 래핑, 읽기 타임아웃 여유.
- [x] [Review][Defer] 프롬프트 위치 통일 — RAG_USER_PROMPT(context.py)·SYSTEM_PROMPT_BASE(experiment.py)를 스파인 규정대로 /shared/prompts/로 모으는 것은 분해·판단 프롬프트가 추가되는 Story 2.3에서 일괄 — deferred
- [x] [Review][Defer] 문서 내용의 프롬프트 구조 위장(injection) 펜싱 — 현재 코퍼스는 고정 데이터라 위험 낮음. 모델 출력이 검색으로 되돌아가는 4단계 전 구분자 강화 검토 — deferred

## Dev Notes

### 이 스토리의 비교 포인트

Plain(2.1) 대비 추가되는 것은 **검색 1회**뿐이다: `질문 → [임베딩→창고 검색→컨텍스트 조립] → LLM → 봉투`. 앱 본체는 여전히 얇게 — 검색 파이프라인 부품(리트리버·컨텍스트 조립)은 /shared에 두어 3·4단계가 재사용한다(AD-1). 이 단계도 **프레임워크 없음**(LangChain은 3단계부터).

### 아키텍처 가드레일

- **AD-3 (핵심)**: 검색은 `match_documents` RPC로만. LangChain `SupabaseVectorStore` 등 프레임워크 벡터스토어 사용 금지(자체 테이블 생성 위험). 리트리버는 metadata.doc_id 반환, bigint id 노출 금지. 챗봇은 읽기 전용 — upsert/insert/delete 코드가 있으면 안 됨.
- **AD-4**: references = 검색 결과 합집합(이 단계는 1회 검색이므로 그대로), doc_id 중복 제거·순서 유지. 봉투 모델은 shared/schema/envelope.py 그대로 사용 — 수정 불필요.
- **AD-6**: TOP_K(=4)·EMBED_MODEL은 shared/config/experiment.py에서 임포트. RAG 프롬프트도 /shared 단일 정의 — 앱에 프롬프트 문자열 금지.
- **AD-5**: 포트 8002 = experiment.PORT_BASIC_RAG. CORS_ORIGINS 재사용.
- **AD-7**: Supabase 접속은 settings 로더 경유 (`get_settings().supabase_url/key`).

### 기존 코드 재사용 지도 (2.1 산출물 — 재작성 금지)

| 재사용 | 위치 | 쓰임 |
|---|---|---|
| `chat()`, `LLMUnavailableError` | shared/llm.py | LLM 호출 — 타임아웃·토큰 집계·503 패턴 내장 |
| `AskRequest/AskResponse/Reference/Metrics` | shared/schema/envelope.py | 봉투 — Reference가 이미 doc_id/title/content 구조 |
| `TOP_K, EMBED_MODEL, SYSTEM_PROMPT_BASE, PORT_BASIC_RAG, CORS_ORIGINS` | shared/config/experiment.py | 실험 값 |
| 임베딩+RPC 호출 패턴 | shared/indexing/smoke_test.py | `ollama_client.embed(...)` + `client.rpc('match_documents', {...})` 그대로 참고 |
| 서버 스모크 구조(반복 호출·422·한국어 검증) | plain-chatbot/smoke_test.py | 패턴 복제 후 RAG 검증 추가 |

- supabase 클라이언트 생성은 리트리버 모듈에서 lru_cache 싱글턴으로 (shared/llm.py `_client()` 패턴).
- match_documents 반환 행: `{id, content, metadata{doc_id,title}, similarity}` — metadata에서 doc_id/title 추출.

### 이전 스토리 학습 (2.1 리뷰에서)

- ollama 응답 필드는 생략 시 None — `.get(...,0) or 0` 패턴 유지.
- 외부 서비스 호출엔 반드시 타임아웃 (supabase 클라이언트 기본 타임아웃 확인, 필요 시 옵션 설정).
- 인프라 장애는 503+원인 메시지로 (500과 구분).
- 스모크는 반복 호출 경로 포함, JSON 디코드 가드.
- deferred 노트: 응답 잘림(done_reason) 감지는 이 단계에서도 보류 유지 — 컨텍스트 4문단이면 MAX_TOKENS 1024로 충분할 것 [ASSUMPTION — 잘림 관찰 시 재검토].

### 스모크용 검증된 질문 (1.4 스모크 10/10 통과 세트)

sample_questions.json 10건 전부 gold 문서가 상위 4위 내 검색됨을 이미 확인(Story 1.4). 예: "컨트리 팝 곡 Fifteen…" → Fifteen (song) 1위(0.656). 스모크는 이 중 2~3건 사용 권장 — 검색 실패가 아니라 앱 배선 오류를 잡는 게 목적.

### References

- [Source: epics.md#Story 2.2 / ARCHITECTURE-SPINE.md#AD-1,3,4,5,6,7 / PRD FR-5 / 2-1-plain-chatbot.md#Completion Notes·Review Findings / shared/indexing/smoke_test.py]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 리트리버 단독 검증: "Fifteen" 질문 → gold 문서 'Fifteen (song)' 1위 포함 4건 반환
- 서버 스모크(:8002): 질의 3건 전부 gold 문서 references 포함(◎ 3/3), 반복 호출·422·한국어 통과
- 관찰: Plain에서 "정보 없음"이던 Jenny Bae 질문이 문서 근거(1949 vs 1980 생년)로 답변됨 — 검색 효과 실증
- 회귀: check_env·validate_translation·plain 스모크(:8001) 전부 통과

### Completion Notes List

- **AC-1 충족**: 질문 임베딩(bge-m3) → match_documents 상위 4 → 컨텍스트 삽입 → 응답 흐름 동작. 부품은 전부 /shared(retriever·context), 앱은 배선만.
- **AC-2 충족**: references에 doc_id/title/content 포함 반환 — Reference 모델(2.1) 그대로 사용.
- **AC-3 충족**: match_documents RPC만 호출(프레임워크 벡터스토어 없음), 리트리버는 읽기 전용 — 쓰기 코드 없음. metadata.doc_id만 노출(bigint id 미노출).
- **AC-4 충족**: gold supporting_doc_ids가 references에 포함되는 하드 게이트 3/3 통과.
- **2.1 학습 적용**: 타임아웃(TIMEOUT_S)·lru_cache 싱글턴·전용 예외→503 매핑·스모크 반복 호출/422/JSON 가드 패턴 계승.
- 3·4단계 재사용 준비 완료: retrieve(question, k)·build_context/build_rag_prompt는 LangChain·LangGraph 단계가 그대로 임포트할 설계.

### File List

- `shared/db/retriever.py` (신규) — match_documents 커스텀 리트리버(중복 제거·순서 유지, RetrieverUnavailableError)
- `shared/context.py` (신규) — 컨텍스트 조립·RAG 프롬프트 단일 정의
- `basic-rag-chatbot/basic_rag_chatbot/main.py` (신규) — 2단계 FastAPI 앱(:8002)
- `basic-rag-chatbot/smoke_test.py` (신규) — gold 포함 하드 게이트 스모크
- `README.md` (수정) — Basic RAG 실행 절차
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정) — 상태 전이

## Change Log

- 2026-07-06: Story 2.2 구현 완료 — 커스텀 리트리버·컨텍스트 조립 확립, Basic RAG(:8002) 스모크 3/3(gold 포함) 통과. Status → review.
- 2026-07-06: 코드 리뷰 반영 — patch 8건(num_ctx 명시, RPC None·null값·embed 이상·0건 가드, Supabase 타임아웃, 클라이언트 팩토리 공용화, 스모크 견고화), defer 2건(프롬프트 위치 통일→2.3, injection 펜싱→2.4 전). High 주장(프롬프트 잘림)은 최악 실측으로 반증 후 보험 패치 처리. 스모크·plain 회귀 통과. Status → done.
