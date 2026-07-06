---
baseline_commit: 25abd27ee9c2c61cae4dd9c080376d766cad5d6a
---

# Story 2.1: Plain 챗봇 — 첫 응답 봉투

Status: done

## Story

As a 제작자,
I want 검색 없이 LLM 지식만으로 답하는 Plain 챗봇을 공통 봉투 규격으로 세우기를,
So that 비교의 기준선(baseline)이 생기고 봉투·설정 공통 기반이 확립된다.

## Acceptance Criteria

1. **Given** Story 1.1의 기반과 Ollama(llama3.1:8b) 실행 상태 **When** 응답 봉투 Pydantic 모델(/shared/schema), 공정성 설정(/shared/config: 모델명·temperature·max_tokens·시스템 프롬프트 베이스), Ollama 호출 래퍼를 만들고 plain-chatbot FastAPI 앱을 :8001에 띄우면 **Then** `POST /ask {"question": "..."}`가 AD-4 봉투로 응답한다 — references/sub_questions는 빈 배열, iterations 0 (null 금지)
2. **And** latency_ms는 서버 핸들러 전 구간, tokens는 LLM 호출 합산으로 측정된다 (AD-4 값 의미론)
3. **And** 모델·파라미터는 /shared/config에서만 임포트하며 앱 로컬 리터럴이 없다 (AD-6)
4. **And** CORS가 localhost:3000을 허용한다 (AD-5)
5. **And** 한국어 질문에 한국어로 답한다 (FR-4)

## Tasks / Subtasks

- [x] Task 0: 준비 확인 — Ollama에 `llama3.1:8b` 존재 확인(`/api/tags`), check_env 통과 (AC: 1)
- [x] Task 1: 응답 봉투 `shared/schema/envelope.py` (AC: 1)
  - [x] `Reference(doc_id, title, content)` / `Metrics(latency_ms, tokens_prompt, tokens_completion)` / `AskResponse(answer, references=[], sub_questions=[], iterations=0, metrics)` Pydantic 모델 — 기본값으로 빈 배열·0 보장(null 금지)
  - [x] `AskRequest(question: str)` 요청 모델
- [x] Task 2: 공정성 설정 `shared/config/experiment.py` (AC: 3)
  - [x] LLM_MODEL="llama3.1:8b", EMBED_MODEL="bge-m3", TEMPERATURE=0.0, MAX_TOKENS=1024, SYSTEM_PROMPT_BASE(한국어 답변 지시 포함), TOP_K=4, MAX_ITERATIONS=3, TIMEOUT_S=120 — AD-6 단일 정의(이후 3개 챗봇이 그대로 임포트)
  - [x] 포트 상수(PLAIN=8001, BASIC=8002, LANGCHAIN=8003, LANGGRAPH=8004) + CORS_ORIGINS — AD-5
- [x] Task 3: Ollama 호출 래퍼 `shared/llm.py` (AC: 2)
  - [x] `ollama.Client(host=settings.ollama_host)` 로 chat 호출, `prompt_eval_count`/`eval_count`로 토큰 집계 반환 — 4개 앱 공용, 토큰 합산 로직 1곳
- [x] Task 4: plain-chatbot FastAPI 앱 (AC: 1,2,4,5)
  - [x] `plain-chatbot/plain_chatbot/main.py` — `POST /ask`: 핸들러 시작~응답 직전 `perf_counter`로 latency_ms 측정, 봉투 반환. 검색·리트리버 없음(LLM 직접 호출)
  - [x] CORSMiddleware `http://localhost:3000` 허용
  - [x] 실행 절차: `uv run uvicorn plain_chatbot.main:app --port 8001`
- [x] Task 5: 스모크 테스트 (실행형 스크립트 관례) (AC: 1,2,5)
  - [x] 한국어 질문 전송 → 봉투 필드 전부 존재·타입 정합, references==[], sub_questions==[], iterations==0, latency_ms>0, tokens>0, 답변에 한국어 포함 검증. 실패 시 exit 1
- [x] Task 6: README에 plain-chatbot 실행 절차 기록

### Review Findings (2026-07-06)

- [x] [Review][Patch] ollama `prompt_eval_count` 생략 시 None → 500 [shared/llm.py] — `or 0` 방어. 캐시 경로 반복 호출로 재검증.
- [x] [Review][Patch] Ollama 클라이언트 타임아웃 없음 [shared/llm.py] — `timeout=TIMEOUT_S` 적용(AD-6 단일값).
- [x] [Review][Patch] Ollama 장애가 불투명한 500 [plain-chatbot/plain_chatbot/main.py] — LLMUnavailableError(shared) → 503 + 원인 메시지. 다운 시뮬레이션으로 실검증.
- [x] [Review][Patch] 빈·공백 question 미검증 [shared/schema/envelope.py] — field_validator로 strip 후 비면 422. 스모크에 422 케이스 추가.
- [x] [Review][Patch] 스모크 단일 호출 한계 [plain-chatbot/smoke_test.py] — 동일 질문 2회(캐시 경로), JSON 디코드 가드, 빈 질문 422 검증 추가. 통과.
- [x] [Review][Patch] CORS localhost만 허용 [shared/config/experiment.py] — 127.0.0.1:3000 추가.
- [x] [Review][Patch] 정합성 정리 [shared/schema/envelope.py] — metrics 필수화(생략 시 ValidationError 확인), latency 독스트링을 실측 구간("핸들러 시작→봉투 조립 직전")과 일치, Completion Notes 표현 정정.
- [x] [Review][Defer] 응답 잘림(done_reason=length) 미감지 — RAG 단계(2.2+)에서 컨텍스트 길어질 때 필요. shared/llm.py에 done_reason 전달 검토 — deferred
- [x] [Review][Defer] 동시 요청 시 latency_ms에 Ollama 큐 대기 포함 — 단일 사용자 로컬 환경에선 무해. Epic 3 eval 러너는 봇별 순차 호출로 설계해 회피 — deferred
- [x] [Review][Defer] 초장문 question의 num_ctx 침묵 잘림 — 로컬 1인 사용 환경 위험 낮음. eval 데이터는 통제된 200문항 — deferred

## Dev Notes

### 이 스토리의 전략적 위치

여기서 만드는 **봉투(AD-4)·공정성 설정(AD-6)·Ollama 래퍼는 Story 2.2~2.4가 그대로 임포트하는 공통 기반**이다. Plain 앱 자체는 얇지만 shared 산출물의 설계 품질이 Epic 2 전체를 좌우한다. (Epic 1 회고 액션 #5)

### 아키텍처 가드레일 (위반 = 리뷰 반려)

- **AD-1**: plain-chatbot 폴더에는 "질문→LLM→봉투" 흐름만. 공용 로직(봉투·설정·래퍼)은 전부 /shared. 챗봇 앱끼리 임포트 금지.
- **AD-2**: 신규 의존성 불필요 — fastapi 0.139.0, uvicorn 0.50.0, ollama 0.6.2, pydantic 2.13.4 전부 루트에 핀 설치됨. Plain 단계는 LangChain/LangGraph를 쓰지 않는다(프레임워크 없음이 이 단계의 비교 포인트).
- **AD-4 봉투 정확 규격** (스키마·값 의미론 그대로):
  ```json
  {"answer": "str", "references": [{"doc_id","title","content"}], "sub_questions": ["str"], "iterations": 0,
   "metrics": {"latency_ms": 0, "tokens_prompt": 0, "tokens_completion": 0}}
  ```
  - latency_ms = 요청 수신→응답 직전 (서버 측정이 단일 기준)
  - tokens = 해당 요청의 **모든 LLM 호출 합산** (Plain은 1회지만 래퍼는 합산 가능 구조로)
  - iterations = 재검색 횟수 (Plain은 항상 0)
- **AD-5**: 포트 8001 고정, CORS `http://localhost:3000`.
- **AD-6**: temperature 등 실험 값 리터럴을 앱 코드에 쓰지 않는다. SYSTEM_PROMPT_BASE에 "한국어로 답하라" 지시를 포함해 FR-4를 프롬프트 수준에서 보장(4개 앱 공통 적용).
- **AD-7**: OLLAMA_HOST는 기존 `shared/config/settings.py`의 `get_settings()` 경유 — **로더 재작성 금지**, 그대로 사용.
- 무상태 서버 — 대화 기록·세션 저장 없음. 에러는 FastAPI 기본 JSON.

### 기존 코드 현황 (수정 대상)

- `shared/config/settings.py` — .env 로더 **이미 존재**(supabase_url/key, ollama_host). 건드리지 않고 임포트만.
- `shared/schema/__init__.py`, `shared/config/__init__.py` — 빈 파일. envelope/experiment 추가 후 재노출(export) 여부는 프로젝트 관례(모듈 직접 임포트) 따름.
- `plain-chatbot/` — pyproject.toml(workspace 멤버, chatbot-lab 의존)과 빈 패키지 `plain_chatbot/`만 존재. main.py 신규 작성.
- 데이터·창고는 이 스토리에서 **안 씀** (Plain은 검색 없음 — Supabase 접근 코드가 있으면 안 된다).

### 기술 힌트

- ollama 파이썬 클라이언트 chat 응답: `resp["message"]["content"]`, 토큰은 `resp["prompt_eval_count"]`(입력)·`resp["eval_count"]`(출력). options로 `{"temperature": T, "num_predict": MAX_TOKENS}` 전달.
- latency는 `time.perf_counter()` 차이 × 1000, int 반올림.
- 로컬 8B 모델 첫 호출은 모델 로딩으로 수십 초 걸릴 수 있음 — 스모크 테스트 타임아웃은 TIMEOUT_S 기준으로 넉넉히.

### 이전 스토리 학습 (Epic 1)

- 검증은 pytest가 아닌 **실행형 스크립트**(통과/실패 즉시 표시, 실패 시 exit 1) — check_env·validate_translation·smoke_test와 동일 관례.
- 매 스토리 "구현 → 코드 리뷰 반영" 사이클 유지 (회고 액션 #1). 리뷰가 AD 위반·보안·엣지를 실제로 잡아왔음.
- 정확 핀·재현성 중시. 신규 의존성 추가 시 HALT 후 사용자 승인.

### References

- [Source: epics.md#Story 2.1 / ARCHITECTURE-SPINE.md#AD-1,2,4,5,6,7 / PRD FR-4·FR-8·FR-9·NFR-1 / epic-1-retro-2026-07-06.md#액션 아이템]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 래퍼 단독 실호출: "대한민국의 수도는?" → "서울입니다." (tokens 62/4) — 한국어·토큰 집계 확인
- 서버 스모크: latency_ms=532, tokens 63/4, 봉투 전 필드 정합
- CORS 실검증: preflight에서 `http://localhost:3000` 허용 헤더 확인, 타 origin(400) 거부
- 회귀: check_env·validate_translation 통과, 전 모듈 임포트 정상

### Completion Notes List

- **AC-1 충족**: `POST /ask` → AD-4 봉투 응답. references/sub_questions는 Pydantic 기본값으로 빈 배열, iterations 0 — null 자체가 불가능한 구조.
- **AC-2 충족**: latency_ms는 핸들러 시작~봉투 조립 직전 perf_counter, tokens는 ollama `prompt_eval_count`/`eval_count` — 토큰 필드 해석은 shared/llm.py 1곳(다중 호출 합산은 호출자 책임, Plain은 1회 호출).
- **AC-3 충족**: main.py에 실험 값 리터럴 없음 — LLM_MODEL·TEMPERATURE(0.0)·MAX_TOKENS(1024)·SYSTEM_PROMPT_BASE 전부 shared/config/experiment.py 단일 정의에서 임포트.
- **AC-4 충족**: CORSMiddleware가 CORS_ORIGINS(=[:3000])만 허용 — preflight 실검증.
- **AC-5 충족**: SYSTEM_PROMPT_BASE에 한국어 답변 지시 포함, 스모크에서 한국어 응답 확인.
- **공통 기반 확립**(회고 액션 #5): envelope·experiment·llm 래퍼는 Story 2.2~2.4가 그대로 임포트할 설계 — 앱은 “질문→호출→봉투 조립”만 담당.
- TEMPERATURE=0.0 채택 근거: 재현성 우선(같은 질문 → 최대한 같은 답 → 4단계 비교·평가의 노이즈 최소화).
- 검증은 프로젝트 관례대로 실행형 스크립트(smoke_test.py). Supabase 접근 코드 없음(Plain 단계 규격).

### File List

- `shared/schema/envelope.py` (신규) — AD-4 봉투 Pydantic 모델(AskRequest/Reference/Metrics/AskResponse)
- `shared/config/experiment.py` (신규) — AD-6 공정성 설정 단일 정의 + AD-5 포트/CORS
- `shared/llm.py` (신규) — Ollama chat 래퍼(토큰 집계 단일화)
- `plain-chatbot/plain_chatbot/main.py` (신규) — 1단계 FastAPI 앱(:8001)
- `plain-chatbot/smoke_test.py` (신규) — 봉투·규격·한국어 스모크 테스트
- `README.md` (수정) — 챗봇 실행 섹션 추가
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정) — 상태 전이

## Change Log

- 2026-07-06: Story 2.1 구현 완료 — 공통 봉투·공정성 설정·LLM 래퍼 확립, Plain 챗봇(:8001) 스모크·CORS 검증 통과. Status → review.
- 2026-07-06: 코드 리뷰 반영 — patch 7건 적용(토큰 None→500 버그 수정·실증 재현, 타임아웃, 503 매핑, 빈 질문 422, 스모크 반복 호출 강화, CORS 127.0.0.1, metrics 필수화), defer 3건 기록. 강화 스모크·503 시뮬레이션·회귀 통과. Status → done.
