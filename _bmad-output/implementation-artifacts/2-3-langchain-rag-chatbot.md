---
baseline_commit: 46907da0a7b07e76c96fe948c2ddcbcf6934eca7
---

# Story 2.3: LangChain RAG 챗봇 — 하위 질문 분해

Status: done

## Story

As a 제작자,
I want 복합 질문을 하위 질문으로 분해해 각각 검색하는 LangChain 챗봇을,
So that 체인 오케스트레이션이 멀티홉 대응을 얼마나 개선하는지 확인한다.

## Acceptance Criteria

1. **Given** Story 2.2의 리트리버·조립 함수 **When** 분해 프롬프트(/shared/prompts 단일 정의)와 LangChain 1.x 체인으로 langchain-rag-chatbot 앱을 :8003에 띄우면 **Then** 멀티홉 질문이 하위 질문 2개 이상으로 분해되어 각각 검색된다 (FR-6)
2. **And** sub_questions 필드와 서버 stdout 로그 양쪽에 분해 결과가 기록된다 (AR-12)
3. **And** references는 전체 검색 라운드의 합집합(doc_id 중복 제거)이다 (AD-4)
4. **And** 동일 리트리버·컨텍스트 조립 함수를 재사용하며 로컬 재구현이 없다 (AD-1/AD-6)

## Tasks / Subtasks

- [x] Task 0: 준비 확인 — check_env, 창고 1996건, langchain 1.3.11·langchain-ollama 설치 확인 (AC: 1)
- [x] Task 1: 프롬프트 통일 `shared/prompts/__init__.py` (2.2 리뷰 defer 이행) (AC: 1)
  - [x] SYSTEM_PROMPT_BASE(experiment.py에서 이동)·RAG_USER_PROMPT(context.py에서 이동)·DECOMPOSE_PROMPT(신규)를 /shared/prompts 한 곳에 정의 — 스파인 AD-6 "단계 고유 프롬프트 전부 /shared/prompts/" 규정 이행
  - [x] experiment.py·context.py·plain/basic 앱의 임포트 경로 갱신 — 2.1·2.2 스모크 회귀로 무파괴 확인
  - [x] DECOMPOSE_PROMPT: 복합 질문 → 검색용 하위 질문(한 줄에 1개, 2~4개) 출력 지시. 단순 질문이면 그대로 1개 반환 허용
- [x] Task 2: 분해 체인 `langchain-rag-chatbot/langchain_rag_chatbot/chain.py` (AC: 1,2,3,4)
  - [x] `ChatOllama`(langchain-ollama)를 experiment 값(LLM_MODEL·TEMPERATURE·MAX_TOKENS·NUM_CTX)으로 생성 — 파라미터는 experiment.py에서만 (AD-6)
  - [x] 분해 단계: DECOMPOSE_PROMPT | ChatOllama | 라인 파서(빈 줄·번호 제거) → sub_questions. 파싱 결과 0개면 원 질문 1개로 폴백(500 방지)
  - [x] 검색 단계: 각 sub_question마다 `shared.db.retriever.retrieve` 호출 → doc_id 기준 합집합(순서 유지) — 리트리버·조립 로컬 재구현 금지 (AC-4)
  - [x] 답변 단계: 합집합 references로 `shared.context.build_rag_prompt`(원 질문 기준) → 최종 답변
  - [x] 토큰 합산: 분해 호출 + 최종 호출의 usage_metadata(input/output_tokens) 합산 — AD-4 "모든 LLM 호출 합산"
  - [x] stdout 로그: 분해 결과(`[분해] 원질문 → 하위질문들`) print (AR-12)
- [x] Task 3: FastAPI 앱 `langchain-rag-chatbot/langchain_rag_chatbot/main.py` (AC: 1,2)
  - [x] `POST /ask` :8003(PORT_LANGCHAIN_RAG), CORS_ORIGINS, latency 핸들러 전 구간, 봉투(sub_questions·references 채움, iterations=0)
  - [x] LLMUnavailableError/RetrieverUnavailableError + LangChain 쪽 연결 예외 → 503
- [x] Task 4: 스모크 테스트 `langchain-rag-chatbot/smoke_test.py` (AC: 1,2,3)
  - [x] 멀티홉 질문(2.2 검증 세트 재사용)에서 sub_questions ≥ 2 하드 게이트
  - [x] references 합집합에 gold doc_id 포함, doc_id 중복 없음, iterations==0
  - [x] 봉투 정합·빈 질문 422·한국어 답변 — 기존 패턴 계승
- [x] Task 5: README에 langchain-rag 실행 절차 + 분해 동작 설명 1줄

### Review Findings (2026-07-06)

- [x] [Review][Patch] 파서가 구분자 없는 숫자 시작 문장("1999년에…")의 앞 2글자를 절단 (High) [chain.py] — 구분자 필수 정규식(^\d{1,2}[.)]\s*)으로 교체. 파서 단위 검사 4종을 스모크에 추가.
- [x] [Review][Patch] Ollama 다운·모델 미설치가 500 — ollama 클라이언트는 접속 거부를 빌트인 ConnectionError로 변환, ResponseError는 httpx 계열 아님 (High) [main.py] — (httpx.HTTPError, ConnectionError, ollama.ResponseError) → 503. 다운 시뮬레이션으로 503 실검증. 죽은 LLMUnavailableError catch 제거.
- [x] [Review][Patch] ChatOllama 타임아웃 부재(무한 대기, 1·2단계와 조건 불일치) (High) [chain.py] — client_kwargs={"timeout": TIMEOUT_S}로 정렬.
- [x] [Review][Patch] MAX_SUB_QUESTIONS 앱 로컬 리터럴(AD-6 위반) [chain.py→experiment.py] — shared/config로 이동.
- [x] [Review][Patch] 분해 출력의 메타 줄("하위 질문:")·1-2글자 조각·중복이 검색 라운드 소모 [chain.py] — 헤더/짧은 줄 제외 + dict.fromkeys 중복 제거 + 과분해 절단 시 stdout 로그(AR-12).
- [x] [Review][Patch] 최종 호출 튜플 직접 전달이 의도임을 주석화(LCEL 전환 시 문서 '{' KeyError 함정) [chain.py]
- [x] [Review][Decision→기록] 하위 질문 1건 검색 실패 시 전체 503 [ASSUMPTION 재검토 완료] — 창고 1,996건에서 cosine 검색은 항상 4건 반환하므로 0건=인프라 장애. 부분 성공 허용보다 전체 503이 단순·공정(라운드 수 변동이 비교 오염) — 유지 결정.
- [x] [Review][Defer] ChatOllama vs ollama.Client 내부 기본값 차이(keep_alive 등)로 인한 단계 간 클라이언트 조건 미세 차이 — 타임아웃·파라미터는 정렬 완료. Epic 3 평가에서 지표 이상 시 재점검 — deferred

## Dev Notes

### 이 스토리의 비교 포인트

Basic(2.2) 대비 추가: **질문을 쪼개서 여러 번 검색**. "A와 B 중 누가 더 어린가?" → "A는 몇 년생인가?"+"B는 몇 년생인가?" 각각 검색 → 근거 합쳐 답변. LangChain은 이 다단계 흐름(분해→검색→답변)을 체인으로 엮는 데 처음 사용된다. 검색·조립·LLM 파라미터는 전부 기존 shared 부품 재사용 — **새로 등장하는 것은 오케스트레이션뿐**이라는 게 이 단계의 학습 포인트.

### 아키텍처 가드레일

- **AD-2**: LangChain 1.3.11·langchain-core 1.4.8·langchain-ollama 1.1.0 이미 핀 설치 — 신규 의존성 없음. `langgraph` 사용 금지(4단계 전용). `langchain.agents`·`langgraph.prebuilt` 금지.
- **AD-3**: 검색은 여전히 shared retriever만. LangChain의 `SupabaseVectorStore`·`VectorStoreRetriever` 사용 금지 — 커스텀 리트리버를 함수로 직접 호출하거나 RunnableLambda로 감싼다.
- **AD-4**: references = **전체 라운드 합집합** — retrieve()는 호출 1회 내 중복만 제거하므로 라운드 간 합집합은 체인에서 수행(doc_id 기준, 순서 유지). tokens = 분해+최종 2회 이상 호출 합산.
- **AD-6**: ChatOllama 생성 인자(model·temperature·num_predict·num_ctx)는 experiment.py 값만. 분해 프롬프트 포함 모든 프롬프트는 /shared/prompts.
- **AD-5**: :8003 = PORT_LANGCHAIN_RAG.
- 무상태·에러 503 매핑·CORS는 2.1·2.2와 동일 패턴.

### 기존 코드 재사용 지도

| 재사용 | 위치 | 비고 |
|---|---|---|
| `retrieve()` | shared/db/retriever.py | sub_question마다 호출. 0건 시 RetrieverUnavailableError 발생함 — 하위 질문 일부 실패 처리 방침: 해당 라운드만 건너뛰기보다 **전체 503이 단순**(공정성·단순성 우선) [ASSUMPTION — 구현 시 재검토] |
| `build_rag_prompt()` | shared/context.py | 최종 답변 프롬프트 — 원 질문 + 합집합 references |
| `chat()` 대신 ChatOllama | — | 이 단계는 LangChain 체인이 학습 목적이므로 LLM 호출도 ChatOllama 사용. 단 파라미터 원천은 동일(experiment.py). shared.llm.chat은 분해 단계에 안 씀 |
| 봉투·422 검증 | shared/schema/envelope.py | 무변경 |
| 스모크 패턴 | basic-rag-chatbot/smoke_test.py | ID 고정 3건 세트 재사용 |

### 기술 힌트

- `langchain_ollama.ChatOllama(model=LLM_MODEL, temperature=TEMPERATURE, num_predict=MAX_TOKENS, num_ctx=NUM_CTX, base_url=get_settings().ollama_host)` — base_url 미지정 시 localhost 기본이지만 AD-7상 settings 경유 명시.
- 토큰: `AIMessage.usage_metadata` → `{"input_tokens": N, "output_tokens": M, ...}`. 각 invoke 결과에서 합산.
- 체인 구성은 LCEL 파이프(`prompt | llm | parser`)나 일반 함수 조합 모두 가능 — 학습 목적상 분해 단계는 LCEL로, 전체 흐름은 읽기 쉬운 함수로 [권장].
- 분해 출력 파싱: 줄 단위 split → strip → "1. ", "- " 접두 제거 → 빈 줄 제외 → 최대 4개(과분해 방지). 원 질문과 동일한 1개만 나오면 그대로 진행(단순 질문 경로).
- ChatOllama 연결 실패 예외는 httpx 계열 — 503 매핑 시 `httpx.HTTPError`도 잡을 것.

### 이전 스토리 학습

- `.get(...) or 기본값` 패턴 (null 필드 방어) — usage_metadata 부재 시 0 처리.
- 타임아웃 명시 — ChatOllama에도 (지원 파라미터 확인, 미지원 시 클라이언트 수준 대안 기록).
- 스모크: ID 고정·반복 호출·422·JSON 가드.
- 프롬프트 잘림: NUM_CTX=8192 명시로 해소됨 — 다중 라운드 합집합 컨텍스트도 최악 실측(5,100) 대비 여유 확인할 것(합집합은 최대 12문단 아님 — 하위질문 3개×4문단 중복 제거 후 보통 6~10문단, 걱정되면 스모크에서 tokens_prompt 출력 확인).

### References

- [Source: epics.md#Story 2.3 / ARCHITECTURE-SPINE.md#AD-1~7 / PRD FR-6·AR-12 / 2-2-basic-rag-chatbot.md#Review Findings(defer: 프롬프트 통일) / deferred-work.md]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 체인 단독 검증: "Jenny Bae vs Lionel Richie" → 분해 2건("각자의 생년월일") → 합집합 8건(gold 2건 포함) → 정답
- 서버 스모크(:8003): 2건 모두 분해 2개·gold 포함·무중복·한국어. tokens_prompt 1,551/1,118 (2회 호출 합산, NUM_CTX 8192 내 여유)
- stdout [분해] 로그 서버 로그에서 확인 (AR-12)
- 회귀: plain·basic 스모크(프롬프트 이동 영향권)·check_env·validate_translation 통과

### Completion Notes List

- **AC-1 충족**: 멀티홉 질문이 하위 질문 2개로 분해되어 각각 검색됨 — 스모크 2건 하드 게이트 통과.
- **AC-2 충족**: sub_questions 필드 + stdout `[분해]` 로그 양쪽 기록.
- **AC-3 충족**: references = 라운드 합집합(doc_id 중복 제거·순서 유지) — 8건(4+4) 무중복 확인.
- **AC-4 충족**: retrieve()·build_rag_prompt() 재사용, 로컬 재구현 없음. LangChain은 오케스트레이션(분해 LCEL 파이프 + 흐름 함수)만 담당.
- **프롬프트 통일 이행**(2.2 defer): SYSTEM_PROMPT_BASE·RAG_USER_PROMPT·DECOMPOSE_PROMPT를 shared/prompts/로 통합, 2.1·2.2 임포트 경로 갱신 후 회귀 무파괴 확인.
- 토큰 = 분해+최종 2회 호출 usage_metadata 합산(.get or 0 방어). ChatOllama 파라미터는 experiment.py 값만(+base_url settings 경유).
- 분해 파싱 폴백: 0개 파싱 시 원 질문 1개로 진행(500 방지). 상한 4개(과분해 방지).

### File List

- `shared/prompts/__init__.py` (신규) — 프롬프트 단일 정의(SYSTEM_PROMPT_BASE·RAG_USER_PROMPT·DECOMPOSE_PROMPT)
- `shared/config/experiment.py` (수정) — SYSTEM_PROMPT_BASE 이동으로 제거
- `shared/context.py` (수정) — RAG_USER_PROMPT를 prompts에서 임포트
- `plain-chatbot/plain_chatbot/main.py` (수정) — 임포트 경로 갱신
- `basic-rag-chatbot/basic_rag_chatbot/main.py` (수정) — 임포트 경로 갱신
- `langchain-rag-chatbot/langchain_rag_chatbot/chain.py` (신규) — 분해→검색→답변 체인
- `langchain-rag-chatbot/langchain_rag_chatbot/main.py` (신규) — 3단계 FastAPI 앱(:8003)
- `langchain-rag-chatbot/smoke_test.py` (신규) — 분해≥2·gold 포함 하드 게이트
- `README.md` (수정) — 3단계 실행 절차
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정) — 상태 전이

## Change Log

- 2026-07-06: Story 2.3 구현 완료 — 분해 체인·프롬프트 통일(defer 이행), 스모크 2/2(분해≥2·gold 포함) 통과. Status → review.
- 2026-07-06: 코드 리뷰 반영 — High 3건(파서 숫자 절단, 503 매핑 구멍, ChatOllama 타임아웃) 포함 patch 6건+결정 1건 적용. 파서 단위 검사·503 시뮬레이션·스모크 재검증 통과. Status → done.
