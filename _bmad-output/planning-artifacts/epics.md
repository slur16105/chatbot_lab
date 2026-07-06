---
stepsCompleted: [1, 2, 3, 4]
inputDocuments:
  - _bmad-output/planning-artifacts/prds/prd-chatbot_lab-2026-07-05/prd.md
  - _bmad-output/planning-artifacts/prds/prd-chatbot_lab-2026-07-05/addendum.md
  - _bmad-output/planning-artifacts/architecture/architecture-chatbot_lab-2026-07-05/ARCHITECTURE-SPINE.md
  - _bmad-output/planning-artifacts/ux-designs/ux-chatbot_lab-2026-07-05/DESIGN.md
  - _bmad-output/planning-artifacts/ux-designs/ux-chatbot_lab-2026-07-05/EXPERIENCE.md
---

# chatbot_lab - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for chatbot_lab, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories.

## Requirements Inventory

### Functional Requirements

FR-1: HotpotQA에서 멀티홉 중심 서브셋 추출 — 평가 질문 200개, 질문당 근거·방해 문단 약 10개
FR-2: 질문·문서·정답 전체 한국어 1회 배치 번역 (질문+문서+정답 묶음 번역, answer-span 보존 검증, Claude Code 세션 처리)
FR-3: 번역본 파일 저장 후 전 단계 재사용 — 실시간 번역 금지
FR-4: Plain 챗봇 — 검색 없이 LLM 지식만으로 한국어 응답
FR-5: Basic RAG — 임베딩 → Supabase 벡터 검색 1회 → 컨텍스트 삽입 → 응답
FR-6: LangChain RAG — 체인으로 리트리버 모듈화, 하위 질문 분해·각각 검색, 분해 결과 로그 기록
FR-7: LangGraph RAG — 검색→판단→질의 재작성 재검색 루프, 최대 3회, 반복 판단·횟수 로그 기록
FR-8: 4개 챗봇 동일 LLM(llama3.1:8b)·임베딩(bge-m3)·벡터 저장소(Supabase pgvector)·데이터셋 — 차이는 아키텍처뿐
FR-9: 각 챗봇 HTTP API 호출 가능 (UI·평가 공용 창구)
FR-10: 평가 질문 전체 자동 질의·수집·저장, --limit 옵션으로 개수 조절 (개발 중 10~20개, 본 실험 200개 1회)
FR-11: 검색 정확도 — 정답 근거 문단의 검색 결과 상위 k개 포함 비율(recall@k) 측정
FR-12: 답변 채점 — 상위 모델이 의미 동일성 채점 (정답/부분정답/오답 + 근거, Claude Code 세션 처리)
FR-13: 응답 시간·토큰 사용량 챗봇별 기록
FR-14: 평가 리포트 생성 — 4개 지표 단계별 비교 표+그래프, 멀티홉 정답률 그래프 포함
FR-15: 질문 1개 입력 → 4개 챗봇 API 동시 호출, 답변 나란히 표시
FR-16: 답변 옆 응답 시간·참조 문서·토큰 사용량 표시
FR-17: 한 챗봇 실패·지연 시에도 나머지 3개 정상 표시 (패널별 격리·재시도)
FR-18: 공통 로직 /shared 1회 구현·재사용, 챗봇 폴더에는 해당 단계 아키텍처 차이만

### NonFunctional Requirements

NFR-1: 실험 공정성 — 모델·데이터·프롬프트·온도 등 조건 4단계 동일 고정 및 문서화 (최우선 원칙)
NFR-2: 재현성 — 데이터 준비~평가 스크립트 재실행 가능, 수작업은 README 기록
NFR-3: 로컬 실행 — LLM 추론 전부 로컬(Ollama) 무료, 유료 호출은 1회성 번역·채점 한정
NFR-4: 비밀 정보 — Supabase 키 등 .env 관리, 커밋 금지
NFR-5: 알려진 제약 — Llama 3.1 8B 한국어 약함, 절대 정답률 해석 시 함께 기록 (2차 모델 비교 근거)

### Additional Requirements

- AR-1 (AD-1): 폴더-퍼-아키텍처 모노레포 + /shared 공유 코어. 챗봇 앱 간 임포트 금지, UI·eval은 HTTP만
- AR-2 (AD-2): 스택 고정 — Python 3.12+/FastAPI 0.139.x/LangChain 1.3.x/langchain-ollama 1.1.x/LangGraph 1.2.x StateGraph(prebuilt 금지)/Next.js 16. 착수 시 패치 버전 재확인
- AR-3 (AD-3): Supabase `documents` 단일 테이블(id bigint PK, content text, metadata jsonb {doc_id,title}, embedding vector(1024), cosine) + `match_documents` SQL 함수 생성. 쓰기는 /shared 인덱싱 스크립트만. 프레임워크 자체 테이블 생성 금지 — 커스텀 리트리버 사용. HNSW 생략
- AR-4 (AD-4): 공통 응답 봉투 POST /ask — {answer, references[{doc_id,title,content}], sub_questions[], iterations, metrics{latency_ms,tokens_prompt,tokens_completion}}. Pydantic 모델 /shared 1곳. 값 의미론: references=전체 검색 합집합(중복 제거), latency=서버 핸들러 전 구간, tokens=전 LLM 호출 합산, iterations=재검색 횟수(0 가능)
- AR-5 (AD-5): 포트 plain 8001 / basic 8002 / langchain 8003 / langgraph 8004 / UI 3000, CORS localhost:3000 허용
- AR-6 (AD-6): 공정성 값 /shared/config 단일 정의 — 모델명·temperature·max_tokens·top-k=4·컨텍스트 조립 함수·중복 제거 규칙·TIMEOUT_S=120·LangGraph 최대 3회. 단계 고유 프롬프트 전부 /shared/prompts/ 단일 정의
- AR-7 (AD-7): 루트 .env 1개(SUPABASE_URL, SUPABASE_KEY, OLLAMA_HOST) + /shared settings 로더. 앱별 .env 금지
- AR-8 (AD-8): uv workspace — 루트 pyproject.toml, 폴더별 멤버, 버전 핀 루트 관리 (프로젝트 초기 셋업 스토리에 영향)
- AR-9 (AD-9): 데이터 계약 — hotpotqa_ko.json / docs_ko.json / sample_questions.json 필드 고정, difficulty enum(easy/medium/hard), answer-span 보존 검증·위반 리포트
- AR-10 (AD-9): 평가 이음새 — responses-{run_id}.json → judgments-{run_id}.json → report-{run_id}.md(+그래프). 결과는 로컬 파일
- AR-11: run_all 스크립트로 4서버+UI 일괄 기동. 로컬 전용, 인증 없음
- AR-12: 로깅 — 하위 질문·반복 판단은 봉투 필드 + 서버 stdout 양쪽 기록. 서버 무상태(세션·기록 저장 없음)
- AR-13: 🎲 예시 질문 — /shared 생성 sample_questions.json을 UI 빌드 시 정적 복사 (백엔드 직접 조회 금지)

### UX Design Requirements

UX-DR1: DESIGN.md 토큰 기반 커스텀 CSS 구현 — 크림 캔버스/흰 패널/말풍선 팔레트, 봇별 계열색 4종(옐로/코랄/라벤더/틸), 시스템 폰트 스택, 갈색 계열 그림자 3단, 직각 모서리 금지(라운드 체계)
UX-DR2: 컴포넌트 8종 — answer-panel(아바타+별명), chat-bubble(기본/hint/sub/best 변형), metrics-footer(⏱🎫📄 칩), badge-loop(재검색 배지), reference-docs(접기/펼치기), ask-bar(입력+🎲+전송), loading-typing(타이핑 점), error-state(다시 시도)
UX-DR3: 단일 화면 IA — 헤더 + 4열 답변 그리드 + 하단 고정 입력 바. 기록·설정·라우팅 없음, 데스크톱 전용(1360px 중앙)
UX-DR4: 마이크로카피 — 존댓말+가벼운 톤, 봇별 별명·로딩 문구, 초기 안내 문구, 기술 용어 금지 (EXPERIENCE.md Voice/Tone Do/Don't 표 준수)
UX-DR5: 상태 패턴 — 4패널 독립 도착(먼저 끝난 패널부터 표시), 패널별 에러+해당 패널만 재시도, 새 질문 시 전체 교체, 타임아웃 시 에러 전환
UX-DR6: 참조 문서 접기/펼치기 — 기본 접힘, 라벨 "📄 참조 문서 N건", button+aria-expanded, 패널 계열색 pill
UX-DR7: LangGraph 재검색 배지 "🔄 재검색 N회"(0회 숨김), LangChain 하위질문 sub 말풍선 표시
UX-DR8: 접근성 — 모든 상호작용 요소 Tab 도달·Enter/Space 작동, 포커스 링 coral 2px, aria-live="polite" 패널 도착 알림, pill 텍스트 -deep 톤 대비
UX-DR9: 상호작용 — Enter 전송(한 줄 입력, Shift+Enter 없음), 클릭 토글, 모달·호버 전용 기능·무한 스크롤 금지
UX-DR10: 🎲 버튼 — 입력창 채우기만(자동 전송 금지), 사용자 수정 가능

### FR Coverage Map

FR-1: Epic 1 - HotpotQA 멀티홉 서브셋 추출 (200문항)
FR-2: Epic 1 - 한국어 배치 번역 + answer-span 보존 검증
FR-3: Epic 1 - 번역본 파일 저장·전 단계 재사용
FR-4: Epic 2 - Plain 챗봇
FR-5: Epic 2 - Basic RAG 챗봇
FR-6: Epic 2 - LangChain RAG 챗봇 (하위질문 분해)
FR-7: Epic 2 - LangGraph RAG 챗봇 (재검색 루프 최대 3회)
FR-8: Epic 2 - 4개 챗봇 동일 조건 (shared/config)
FR-9: Epic 2 - 공통 HTTP API (POST /ask 봉투)
FR-10: Epic 3 - 자동 수집 러너 (--limit)
FR-11: Epic 3 - 검색 recall@k 측정
FR-12: Epic 3 - LLM 채점 이음새 (responses→judgments)
FR-13: Epic 3 - 응답 시간·토큰 기록
FR-14: Epic 3 - 비교 리포트 + 그래프 생성
FR-15: Epic 4 - 4패널 동시 질의·나란히 표시
FR-16: Epic 4 - 지표·참조 문서 표시
FR-17: Epic 4 - 패널별 실패 격리·재시도
FR-18: Epic 2 - /shared 공통 기반 재사용 (Epic 1의 초기 셋업 포함)

## Epic List

### Epic 1: 한국어 실험 데이터 준비
프로젝트 기반(uv workspace, .env, 폴더 뼈대)을 세우고, HotpotQA 서브셋을 한국어로 번역·검증하여 Supabase 문서 창고에 인덱싱한다. 완료 시 번역된 200문항과 검색 가능한 벡터 창고가 존재한다.
**FRs covered:** FR-1, FR-2, FR-3 (+AR-3, AR-7, AR-8, AR-9)

### Epic 2: 4단계 챗봇 구축
공통 기반(응답 봉투, 공정성 설정, 프롬프트, 커스텀 리트리버) 위에 Plain → Basic RAG → LangChain RAG → LangGraph RAG 4개 FastAPI 앱을 순서대로 구축한다. 완료 시 같은 질문에 4가지 다른 답을 API로 받을 수 있다.
**FRs covered:** FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-18 (+AR-1, AR-2, AR-4, AR-5, AR-6, AR-12)

### Epic 3: 자동 평가 파이프라인
평가 질문을 4개 챗봇에 자동 질의·수집하고, recall@k·채점·시간·토큰을 측정하여 단계별 비교 리포트와 그래프를 생성한다. 완료 시 PRD 목표 2(멀티홉 정답률 그래프)가 산출된다.
**FRs covered:** FR-10, FR-11, FR-12, FR-13, FR-14 (+AR-10)

### Epic 4: 비교 UI
DESIGN.md/EXPERIENCE.md 계약대로 Next.js 비교 화면을 구축한다 — 4패널 독립 도착, 실패 격리, 참조 문서 펼치기, 재검색 배지, 🎲 예시 질문. 완료 시 PRD 목표 3(시연·캡처 가능한 화면)이 달성된다.
**FRs covered:** FR-15, FR-16, FR-17 (+AR-11, AR-13, UX-DR1~10)

## Epic 1: 한국어 실험 데이터 준비

프로젝트 기반(uv workspace, .env, 폴더 뼈대)을 세우고, HotpotQA 서브셋을 한국어로 번역·검증하여 Supabase 문서 창고에 인덱싱한다. 완료 시 번역된 200문항과 검색 가능한 벡터 창고가 존재한다.

### Story 1.1: 프로젝트 기반 셋업

As a 제작자(Slur),
I want uv workspace·환경설정·폴더 뼈대가 한 번에 준비되기를,
So that 이후 모든 스토리가 동일한 기반 위에서 바로 시작할 수 있다.

**Acceptance Criteria:**

**Given** 빈 저장소(문서만 존재)
**When** 루트 pyproject.toml(uv workspace)과 아키텍처 Structural Seed의 폴더 뼈대를 생성하고 `uv sync`를 실행하면
**Then** AD-2 스택(FastAPI, LangChain 1.x, langchain-ollama, LangGraph 1.2.x)이 루트에서 버전 핀으로 설치된다
**And** `.env.example`(SUPABASE_URL, SUPABASE_KEY, OLLAMA_HOST)이 존재하고 `.env`는 gitignore로 차단된다 (AR-7/NFR-4)
**And** `/shared/config`의 settings 로더가 루트 `.env`를 읽어 값을 반환하는 것이 확인 스크립트로 검증된다
**And** README에 실행 준비 절차(Ollama 모델 pull 포함)가 기록된다 (NFR-2)

### Story 1.2: HotpotQA 서브셋 추출

As a 제작자,
I want HotpotQA에서 멀티홉 질문 200개와 관련 문단을 추출해 표준 파일로 저장하기를,
So that 번역·인덱싱·평가가 하나의 원천 데이터를 공유한다.

**Acceptance Criteria:**

**Given** HotpotQA 원본 데이터셋(공개 배포본)
**When** 추출 스크립트를 실행하면
**Then** 멀티홉(hard 포함) 중심 질문 200개가 AD-9 스키마(id, question, answer, supporting_doc_ids, difficulty)로 저장된다 (FR-1)
**And** 질문당 근거+방해 문단 약 10개가 doc_id·title·content 스키마로 중복 없이 저장된다
**And** difficulty 값은 easy|medium|hard만 존재한다
**And** 모든 supporting_doc_ids가 문서 파일에 실제 존재하는지 무결성 검증이 통과한다

### Story 1.3: 한국어 배치 번역과 정답 보존 검증

As a 제작자,
I want 질문·문서·정답 전체를 한국어로 1회 번역하고 정답 표현이 문서에 보존됐는지 검증하기를,
So that 이후 실험이 번역 품질 노이즈 없이 공정하게 진행된다.

**Acceptance Criteria:**

**Given** Story 1.2의 영어 서브셋 파일
**When** Claude Code 세션에서 질문+문서+정답을 묶어 배치 번역하면 (FR-2)
**Then** `shared/data/hotpotqa_ko.json`과 `docs_ko.json`이 AD-9 스키마로 생성된다
**And** answer-span 검증 스크립트가 "정답 문자열이 해당 supporting 문서 번역본에 부분 문자열로 존재"를 전 건 검사하고 위반 목록을 리포트한다
**And** 위반 건은 수정(재번역)되어 최종 위반 0건 또는 잔여 위반이 사유와 함께 문서화된다
**And** 멀티홉 예시 질문 `sample_questions.json`이 생성된다 (AR-13)
**And** 실시간 번역 코드는 어디에도 존재하지 않는다 (FR-3)

### Story 1.4: Supabase 문서 창고 생성과 인덱싱

As a 제작자,
I want 번역된 문서가 Supabase 벡터 창고에 인덱싱되어 검색 가능하기를,
So that RAG 챗봇 3종이 같은 창고에서 공정하게 검색한다.

**Acceptance Criteria:**

**Given** `docs_ko.json`과 Supabase 프로젝트(.env 연결)
**When** `documents` 테이블·`match_documents` 함수 생성 SQL과 인덱싱 스크립트를 실행하면
**Then** AD-3 스키마(embedding vector(1024), metadata {doc_id,title}, cosine)로 전 문서가 1회 삽입된다
**And** 인덱싱 스크립트가 유일한 쓰기 경로이며 재실행 시 중복 삽입되지 않는다(멱등)
**And** 한국어 질의 스모크 테스트에서 match_documents가 관련 문단을 doc_id와 함께 상위 k=4로 반환한다
**And** HNSW 인덱스는 생성하지 않는다 (AD-3 Deferred)

## Epic 2: 4단계 챗봇 구축

공통 기반(응답 봉투, 공정성 설정, 프롬프트, 커스텀 리트리버) 위에 Plain → Basic RAG → LangChain RAG → LangGraph RAG 4개 FastAPI 앱을 순서대로 구축한다. 완료 시 같은 질문에 4가지 다른 답을 API로 받을 수 있다.

### Story 2.1: Plain 챗봇 — 첫 응답 봉투

As a 제작자,
I want 검색 없이 LLM 지식만으로 답하는 Plain 챗봇을 공통 봉투 규격으로 세우기를,
So that 비교의 기준선(baseline)이 생기고 봉투·설정 공통 기반이 확립된다.

**Acceptance Criteria:**

**Given** Story 1.1의 기반과 Ollama(llama3.1:8b) 실행 상태
**When** 응답 봉투 Pydantic 모델(/shared/schema), 공정성 설정(/shared/config: 모델명·temperature·max_tokens·시스템 프롬프트 베이스), Ollama 호출 래퍼를 만들고 plain-chatbot FastAPI 앱을 :8001에 띄우면
**Then** `POST /ask {"question": "..."}`가 AD-4 봉투로 응답한다 — references/sub_questions는 빈 배열, iterations 0 (null 금지)
**And** latency_ms는 서버 핸들러 전 구간, tokens는 LLM 호출 합산으로 측정된다 (AD-4 값 의미론)
**And** 모델·파라미터는 /shared/config에서만 임포트하며 앱 로컬 리터럴이 없다 (AD-6)
**And** CORS가 localhost:3000을 허용한다 (AD-5)
**And** 한국어 질문에 한국어로 답한다 (FR-4)

### Story 2.2: Basic RAG 챗봇 — 검색 1회

As a 제작자,
I want 벡터 검색 1회로 근거를 찾아 답하는 Basic RAG 챗봇을,
So that "검색이 있고 없고"의 차이를 Plain과 비교할 수 있다.

**Acceptance Criteria:**

**Given** Story 1.4의 문서 창고와 Story 2.1의 공통 기반
**When** match_documents를 호출하는 커스텀 리트리버(/shared/db)와 컨텍스트 조립 함수(/shared, 단일)를 만들고 basic-rag-chatbot 앱을 :8002에 띄우면
**Then** 질문 임베딩(bge-m3) → 상위 k=4 검색 → 컨텍스트 삽입 → 응답 흐름이 동작한다 (FR-5)
**And** references에 검색된 문단이 doc_id 포함으로 반환된다 (AD-4)
**And** 프레임워크 자체 테이블이 생성되지 않고 documents 테이블만 읽는다 (AD-3)
**And** supporting 문서가 창고에 있는 질문에 대해 해당 doc_id가 references에 포함되는 스모크 케이스가 통과한다

### Story 2.3: LangChain RAG 챗봇 — 하위 질문 분해

As a 제작자,
I want 복합 질문을 하위 질문으로 분해해 각각 검색하는 LangChain 챗봇을,
So that 체인 오케스트레이션이 멀티홉 대응을 얼마나 개선하는지 확인한다.

**Acceptance Criteria:**

**Given** Story 2.2의 리트리버·조립 함수
**When** 분해 프롬프트(/shared/prompts 단일 정의)와 LangChain 1.x 체인으로 langchain-rag-chatbot 앱을 :8003에 띄우면
**Then** 멀티홉 질문이 하위 질문 2개 이상으로 분해되어 각각 검색된다 (FR-6)
**And** sub_questions 필드와 서버 stdout 로그 양쪽에 분해 결과가 기록된다 (AR-12)
**And** references는 전체 검색 라운드의 합집합(doc_id 중복 제거)이다 (AD-4)
**And** 동일 리트리버·컨텍스트 조립 함수를 재사용하며 로컬 재구현이 없다 (AD-1/AD-6)

### Story 2.4: LangGraph RAG 챗봇 — 판단·재검색 루프

As a 제작자,
I want 정보가 부족하면 질의를 바꿔 재검색하는 LangGraph 챗봇을,
So that 이 프로젝트의 핵심 비교 포인트(반복 루프의 효과)를 실증한다.

**Acceptance Criteria:**

**Given** Story 2.2의 리트리버와 /shared/prompts의 판단·질의 재작성 프롬프트
**When** StateGraph(검색→판단→재작성→재검색, 최대 3회)로 langgraph-rag-chatbot 앱을 :8004에 띄우면
**Then** 판단 노드가 "충분"이면 답변 생성, "부족"이면 재검색하며 최대 반복 도달 시 수집된 컨텍스트로 답한다 (FR-7)
**And** iterations = 재검색 횟수(최초 검색 제외, 0 가능)로 봉투에 기록되고 각 반복의 판단이 stdout에 남는다
**And** langgraph.prebuilt를 사용하지 않는다 (AD-2)
**And** 멀티홉 스모크 질문에서 1회 이상 재검색이 관찰된다

### Story 2.5: 4개 챗봇 일괄 기동과 동일 조건 검증

As a 제작자,
I want 명령 하나로 4개 서버를 켜고 같은 질문에 4가지 답을 받기를,
So that 비교 실험의 전제(동일 조건, 부분 격리)가 성립함을 확인한다.

**Acceptance Criteria:**

**Given** Story 2.1~2.4의 4개 앱
**When** run_all 스크립트(서버 4개 기동)를 실행하고 같은 질문을 4개 포트에 던지면
**Then** 4개 봉투가 각자의 방식(빈 references / 1회 검색 / 분해 / 반복)으로 돌아온다 (FR-9)
**And** 4개 앱이 동일한 config·프롬프트 베이스·리트리버 설정을 사용함이 확인된다 (FR-8/NFR-1)
**And** 서버 1개를 강제 종료해도 나머지 3개는 정상 응답한다 (FR-17 기반)
**And** README에 기동·질의 방법이 기록된다 (NFR-2)

## Epic 3: 자동 평가 파이프라인

평가 질문을 4개 챗봇에 자동 질의·수집하고, recall@k·채점·시간·토큰을 측정하여 단계별 비교 리포트와 그래프를 생성한다. 완료 시 PRD 목표 2(멀티홉 정답률 그래프)가 산출된다.

### Story 3.1: 자동 수집 러너

As a 제작자,
I want 평가 질문을 4개 챗봇에 자동으로 던지고 결과를 파일로 모으기를,
So that 수백 회 질의를 수작업 없이 재현 가능하게 돌릴 수 있다.

**Acceptance Criteria:**

**Given** 기동된 4개 챗봇과 hotpotqa_ko.json
**When** `--limit N` 옵션으로 수집 러너를 실행하면 (FR-10)
**Then** 질문 N개 × 4봇의 봉투 전문이 `responses-{run_id}.json`에 질문·정답과 함께 저장된다 (AR-10)
**And** 개별 호출 실패·타임아웃(TIMEOUT_S=120)은 해당 건만 실패로 기록되고 러너는 계속 진행한다
**And** 실행 중 진행 상황(n/N)이 표시된다
**And** 동일 입력 재실행 시 새 run_id로 저장되어 이전 결과를 덮어쓰지 않는다 (NFR-2)

### Story 3.2: 검색 정확도·지표 산출

As a 제작자,
I want 검색 recall@k와 응답 시간·토큰이 챗봇별로 계산되기를,
So that 답변 품질 외의 정량 비교(정확도·비용)가 가능하다.

**Acceptance Criteria:**

**Given** responses-{run_id}.json
**When** 지표 산출 스크립트를 실행하면
**Then** RAG 3종에 대해 supporting_doc_ids가 references에 포함된 비율(recall@k)이 계산된다 (FR-11, AD-4 모집단 기준)
**And** 챗봇별 latency_ms·tokens 평균/중앙값이 집계된다 (FR-13)
**And** Plain은 recall 대상에서 제외된다
**And** 산출 결과가 지표 파일로 저장되어 리포트 단계가 재사용한다

### Story 3.3: LLM 채점 이음새

As a 제작자,
I want 정답과 챗봇 답변의 의미 동일성을 상위 모델이 채점한 결과를 표준 파일로 받기를,
So that 문자열이 달라도 공정한 정답 판정이 이뤄진다.

**Acceptance Criteria:**

**Given** responses-{run_id}.json
**When** 채점용 입력을 생성하고 Claude Code 세션에서 채점을 수행하면 (FR-12)
**Then** `judgments-{run_id}.json`에 질문 id별 4봇 판정(정답/부분정답/오답)과 근거가 저장된다 (AR-10)
**And** 채점 프롬프트(루브릭)가 파일로 문서화되어 재사용 가능하다 (NFR-2, addendum §4 기준)
**And** 판정 분포 요약(봇별 정답/부분/오답 수)이 출력된다
**And** 채점 신뢰도 표본 검증(사람 대조 20~50건) 수행 여부가 이 스토리에서 결정·기록된다 (OQ-A 해소)

### Story 3.4: 비교 리포트와 그래프

As a 제작자,
I want 4개 지표를 단계별로 비교하는 리포트와 그래프를,
So that "어느 단계부터 멀티홉이 풀리는가"를 눈으로 확인하고 결론을 쓸 수 있다.

**Acceptance Criteria:**

**Given** 지표 파일과 judgments-{run_id}.json
**When** 리포트 스크립트를 실행하면
**Then** `report-{run_id}.md`에 4개 지표(정답률, recall@k, 응답 시간, 토큰)의 단계별 비교 표가 생성된다 (FR-14)
**And** 멀티홉 정답률 그래프 이미지(단계별 막대)가 생성·포함된다 (PRD 목표 2·성공 지표)
**And** 질문 유형별(bridge/comparison) 정답률 분해가 포함된다 (수정 2026-07-06: 본 서브셋 difficulty는 전부 hard로 확인되어(Story 1.2) difficulty 분해는 무의미 — Epic 2 회고 결정)
**And** NFR-5(모델 한국어 제약)가 리포트 해석 주석으로 명시된다

## Epic 4: 비교 UI

DESIGN.md/EXPERIENCE.md 계약대로 Next.js 비교 화면을 구축한다 — 4패널 독립 도착, 실패 격리, 참조 문서 펼치기, 재검색 배지, 🎲 예시 질문. 완료 시 PRD 목표 3(시연·캡처 가능한 화면)이 달성된다.

### Story 4.1: 화면 뼈대와 디자인 토큰

As a 제작자,
I want DESIGN.md 토큰이 적용된 단일 화면 뼈대(헤더+4패널+입력 바)를,
So that 이후 컴포넌트가 확정된 시각 규칙 위에 일관되게 올라간다.

**Acceptance Criteria:**

**Given** Next.js 16(App Router) 프로젝트와 DESIGN.md
**When** comparison-ui를 :3000에 띄우면
**Then** 크림 캔버스·4열 그리드(1360px 중앙)·하단 고정 입력 바 구조가 렌더링된다 (UX-DR3)
**And** DESIGN.md 팔레트·라운드·그림자·시스템 폰트가 CSS 토큰(변수)으로 정의되어 하드코딩 색상이 없다 (UX-DR1)
**And** 4패널에 봇별 아바타·이름·별명·계열색이 표시된다 (mockups/direction-friendly-chat.html 기준)
**And** 초기 상태 안내 문구가 Voice/Tone 규칙대로 표시된다 (UX-DR4)
**And** 모바일 대응 코드는 없다 (데스크톱 전용 확정)

### Story 4.2: 질문 전송과 4패널 독립 도착

As a 제작자,
I want 질문 하나를 전송하면 4개 답변이 먼저 온 순서대로 각 패널에 도착하기를,
So that 4가지 아키텍처의 속도·품질 차이를 실시간으로 체감한다.

**Acceptance Criteria:**

**Given** run_all로 기동된 4개 챗봇
**When** 질문 입력 후 Enter 또는 전송 버튼을 누르면
**Then** 4개 API(:8001~8004)에 동시 fetch되고 각 패널이 자기 응답 도착 즉시 독립적으로 채워진다 (FR-15, UX-DR5)
**And** 로딩 중 패널에는 타이핑 점과 봇별 로딩 문구가 표시된다
**And** 지표 푸터에 ⏱ 응답시간·🎫 토큰(·📄 문서 수)이 봉투 metrics로 채워진다 (FR-16)
**And** 새 질문 전송 시 4패널 이전 결과가 모두 교체된다 (기록 없음)
**And** 패널 도착이 aria-live="polite"로 알려진다 (UX-DR8)

### Story 4.3: 실패 격리와 패널별 재시도

As a 제작자,
I want 한 챗봇이 느리거나 죽어도 나머지 3개는 멀쩡하고 실패 패널만 다시 시도할 수 있기를,
So that 시연이 끊기지 않는다.

**Acceptance Criteria:**

**Given** 4패널 질의 흐름
**When** 챗봇 하나가 비-200 응답·타임아웃(TIMEOUT_S=120)·연결 거부를 반환하면
**Then** 해당 패널만 에러 상태("😵 응답 실패 — 다시 시도")로 전환되고 나머지 3개 결과는 유지된다 (FR-17)
**And** 다시 시도 버튼은 그 패널의 API만 재호출한다 (UX-DR5)
**And** 에러 상태 시각은 DESIGN.md error 토큰을 따른다
**And** 서버 1개 강제 종료 시나리오가 수동 테스트로 검증된다

### Story 4.4: 답변 상세 — 참조 문서·하위질문·재검색 배지

As a 제작자,
I want 각 답변의 근거(참조 문서)와 과정(하위질문, 재검색 횟수)을 패널에서 확인하기를,
So that "챗봇이 뭘 보고 어떻게 답했는지"가 화면에서 드러난다.

**Acceptance Criteria:**

**Given** 봉투 응답이 도착한 패널
**When** 참조 문서 라벨("📄 참조 문서 N건")을 클릭하면
**Then** 문단 pill 목록이 펼쳐지고 다시 클릭하면 접힌다 — 기본 접힘, button+aria-expanded (UX-DR6)
**And** LangChain 패널에 sub_questions가 sub 말풍선으로 표시된다 (UX-DR7)
**And** LangGraph 패널에 iterations>0이면 "🔄 재검색 N회" 배지가 표시되고 0이면 숨겨진다 (UX-DR7)
**And** Plain 패널에는 hint 말풍선("문서를 찾아보지 않고…")이 표시된다 (UX-DR4)

### Story 4.5: 🎲 예시 질문과 마무리 접근성 점검

As a 제작자,
I want 🎲 버튼으로 예시 멀티홉 질문을 채우고 키보드만으로 전 기능을 쓸 수 있기를,
So that 시연이 매끄럽고 접근성 기준(UX 계약)이 충족된다.

**Acceptance Criteria:**

**Given** sample_questions.json이 빌드 시 정적 복사된 UI (AR-13)
**When** 🎲 버튼을 누르면
**Then** 입력창이 예시 질문으로 채워지기만 하고 자동 전송되지 않으며 수정 가능하다 (UX-DR10)
**And** 입력창·🎲·전송·참조 토글·다시 시도가 모두 Tab 도달·Enter/Space 작동한다 (UX-DR8)
**And** 포커스 링(coral 2px)이 모든 상호작용 요소에서 보인다
**And** run_all이 UI까지 포함해 기동하도록 확장된다 (AR-11)
**And** EXPERIENCE.md Key Flow 1(시연 시나리오)이 처음부터 끝까지 수동 재현된다
