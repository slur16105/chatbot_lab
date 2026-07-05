---
title: "chatbot_lab — Architecture Spine"
type: architecture-spine
purpose: build-substrate
altitude: project→epics
paradigm: "폴더-퍼-아키텍처 모노레포 + 공유 코어 라이브러리(/shared) + 독립 서비스 4개"
scope: chatbot_lab 전체 (4 챗봇 + shared + comparison-ui + eval)
status: final
created: 2026-07-05
updated: 2026-07-05
sources:
  - ../../prds/prd-chatbot_lab-2026-07-05/prd.md
  - ../../ux-designs/ux-chatbot_lab-2026-07-05/EXPERIENCE.md
---

# Architecture Spine — chatbot_lab

## Design Paradigm

**폴더-퍼-아키텍처 모노레포 + 공유 코어 라이브러리(/shared) + 독립 서비스 4개.**

- 각 챗봇 폴더 = 얇은 FastAPI 앱 1개. 그 안에는 해당 단계의 **검색→응답 흐름만** 담는다 (PRD FR-18 — 단계 간 코드를 나란히 비교하는 학습 장치).
- 공통 로직(데이터, 인덱싱, 모델 호출, 봉투 스키마, 설정, 평가)은 전부 `/shared`에 1회 구현.
- 브랜치가 아닌 **폴더 분리**로 4개 버전을 동시 비교. 서버 4개 + UI 1개, 프로세스 격리로 FR-17(부분 실패 격리)을 구조적으로 확보.

의존 방향 (이것 자체가 규칙 — 역방향 임포트 금지):

```mermaid
graph LR
  UI[comparison-ui] -->|HTTP만| APPS[4개 챗봇 앱]
  APPS --> SHARED[shared]
  EVAL[shared/eval] -->|HTTP만| APPS
  SHARED --> OLLAMA[(Ollama)]
  SHARED --> SB[(Supabase pgvector)]
```

- 챗봇 앱끼리는 서로 절대 임포트하지 않는다.
- UI·eval은 챗봇을 HTTP(공통 봉투)로만 안다 — Python 코드 임포트 금지.

## Invariants & Rules

### AD-1 [ADOPTED] — 폴더-퍼-아키텍처 + /shared 공유 코어

- **Binds:** all (FR-17, FR-18)
- **Prevents:** 공통 로직이 4개 폴더에 복제되어 드리프트하는 것 / 아키텍처 차이가 shared에 숨어 비교 불능이 되는 것
- **Rule:** 챗봇 폴더에는 그 단계의 검색→응답 흐름만 둔다. 두 폴더에 같은 코드가 생기면 /shared로 옮겨야 할 신호다 — 단, 각 단계의 핵심 흐름(체인/그래프 정의)은 예외로 각 폴더에서 완결시킨다.

### AD-2 [ADOPTED] — 스택 고정

- **Binds:** all (FR-8, NFR-3)
- **Prevents:** 단계별 라이브러리 버전 차이로 인한 실험 오염, deprecated API 사용
- **Rule:** 아래 Stack 표의 버전을 전 단계 공통으로 고정한다. 3단계는 LangChain 체인만, 4단계만 LangGraph(StateGraph) 사용. `langgraph.prebuilt` 금지(deprecated — `langchain.agents`로 이동됨).

## Stack

| Name | Version |
| --- | --- |
| Python | 3.12+ |
| FastAPI | 0.139.x — 구현 착수 시 현행 패치 버전 재확인 |
| LangChain / langchain-ollama | 1.3.x / 1.1.x — 구현 착수 시 현행 패치 버전 재확인(0.x/1.x대 변동 잦음) |
| LangGraph | 1.2.x (StateGraph) |
| Ollama 모델 | llama3.1:8b |
| 임베딩 | bge-m3 (1024차원, cosine) |
| 벡터 저장소 | Supabase pgvector |
| Next.js | 16.x (App Router) |
| 의존성 도구 | uv (workspace) |

### AD-3 — 공유 벡터 저장소: 프로젝트 소유 스키마 + 단일 쓰기 소유자

- **Binds:** basic-rag, langchain-rag, langgraph-rag, /shared (FR-5~8, NFR-1)
- **Prevents:** 프레임워크가 자체 테이블을 만들어 3개 RAG가 서로 다른 창고를 검색하는 것(공정성 붕괴), 1536차원 기본값 사용, 중복 인덱싱
- **Rule:**
  - 테이블은 `documents` 1개, 프로젝트 소유 스키마: `id bigint PK, content text, metadata jsonb, embedding vector(1024)`. cosine 기준(`<=>` + `vector_cosine_ops`).
  - `metadata` 키 확정: `{"doc_id": str, "title": str}`. doc_id(str, 데이터셋 기준)↔documents.id(bigint, 내부 PK) 매핑의 **단일 소유자는 /shared 인덱싱 스크립트**. 리트리버는 항상 metadata.doc_id를 반환하고, bigint id는 외부 노출 금지.
  - 검색은 `match_documents(query_embedding, match_count, filter)` SQL 함수로만.
  - 인덱싱(쓰기)은 `/shared`의 스크립트만 수행 — 쓰기 소유자 단일. 챗봇 앱은 읽기 전용.
  - LangChain/LangGraph 단계에서 `PGVectorStore`/`SupabaseVectorStore`가 자체 테이블을 생성하게 하지 말 것 — 커스텀 리트리버로 `match_documents`를 호출한다.
  - HNSW 인덱스는 이 규모(1~2천 문단)에선 생략 (→ Deferred).

### AD-4 — 공통 응답 봉투

- **Binds:** 4개 챗봇, comparison-ui, shared/eval (FR-9, FR-15~17, UX 전체)
- **Prevents:** 앱별 응답 스키마 분기로 UI·평가 스크립트가 4벌의 파싱 코드를 갖는 것
- **Rule:** 모든 챗봇은 `POST /ask` `{"question": str}` → 아래 봉투로 응답한다. 해당 없는 필드는 빈 배열/0 (null 금지). 봉투 Pydantic 모델은 `/shared`에 **1곳만** 존재, 4개 앱이 임포트. UI와 eval은 이 봉투만 안다.

```json
{
  "answer": "str",
  "references": [{"doc_id": "str", "title": "str", "content": "str"}],
  "sub_questions": ["str"],
  "iterations": 0,
  "metrics": {"latency_ms": 0, "tokens_prompt": 0, "tokens_completion": 0}
}
```

- 값 의미론(측정 기준 단일화):
  - `references` = 답변 생성에 투입된 **전체 검색 결과의 합집합**(다중 검색 라운드 포함, doc_id 기준 중복 제거, 검색 순서 유지). eval의 recall@k는 이 references를 모집단으로 supporting_doc_ids 포함 여부를 측정.
  - `latency_ms` = **서버 핸들러 전 구간**(요청 수신→응답 직전). 서버 측정이 단일 기준 — UI 타이머는 표시용일 뿐 기록엔 미사용.
  - `tokens_prompt`/`tokens_completion` = **해당 요청의 모든 LLM 호출 합산**.
  - `iterations` = **재검색 횟수**(최초 검색 제외; 재검색 없으면 0) — UX "재검색 N회" 배지·0 숨김 규칙과 일치.
- UX 매핑: `references` → 참조 문서 pill(FR-16), `sub_questions` → LangChain 하위질문 말풍선(FR-6), `iterations` → LangGraph 재검색 배지(FR-7), `metrics` → 지표 푸터(FR-16). 패널별 독립 도착·재시도는 UI가 4개 API를 개별 fetch하므로 봉투 변경 없이 성립.

### AD-5 [ASSUMPTION] — 포트 고정 + CORS

- **Binds:** 4개 챗봇, comparison-ui, shared/eval
- **Prevents:** 포트 충돌·하드코딩 불일치로 UI가 엉뚱한 서버를 호출하는 것
- **Rule:** plain 8001, basic-rag 8002, langchain-rag 8003, langgraph-rag 8004, comparison-ui 3000. 각 FastAPI 앱은 CORS로 `http://localhost:3000` 허용.

### AD-6 — 실험 공정성 설정의 단일 정의 (NFR-1 구조화)

- **Binds:** 4개 챗봇 (NFR-1, FR-8, PRD 반대 지표)
- **Prevents:** 앱별 temperature·top-k·프롬프트 미세 조정으로 실험이 편향되는 것 — 이 프로젝트 최대 실패 모드
- **Rule:** 모델명, temperature, max_tokens, 시스템 프롬프트 베이스, 검색 top-k는 `/shared/config`에 **단 1곳** 정의하고 4개 앱이 임포트한다. 앱 로컬 오버라이드 금지. LangGraph 최대 반복 3회(FR-7)도 여기서 정의. 이 값들이 곧 NFR-1의 "문서화된 고정 조건"이다.
- `/shared/config` 단일 정의 목록 추가:
  - 검색 top-k: k=4 [ASSUMPTION]
  - 컨텍스트 조립 포맷: shared 함수 1개만 사용
  - 참조 중복 제거 규칙 (AD-4 references 의미론과 동일 기준)
  - **단계 고유 프롬프트 전부**: LangChain 분해 프롬프트, LangGraph 판단·질의 재작성 프롬프트 포함 — `/shared/prompts/`에 단일 정의, 앱 로컬 프롬프트 정의 금지
  - TIMEOUT_S=120 [ASSUMPTION — UX 문서의 60초 가정을 대체: LangGraph 3회 반복×로컬 8B 감안. UI·eval 공용 단일값]

### AD-7 [ASSUMPTION] — 설정·비밀 정보 단일화

- **Binds:** all (NFR-4)
- **Prevents:** 앱별 .env 5벌이 서로 어긋나는 것, 키 커밋
- **Rule:** 루트 `.env` 1개(`SUPABASE_URL`, `SUPABASE_KEY`, `OLLAMA_HOST`)만 존재. 읽기는 `/shared`의 settings 로더로만. 앱별 .env 금지. `.env`는 gitignore 유지.

### AD-8 [ASSUMPTION] — 의존성: uv workspace

- **Binds:** Python 코드 전체
- **Prevents:** 폴더별 가상환경 5개에 서로 다른 LangChain 버전이 깔리는 것
- **Rule:** 루트 `pyproject.toml` + uv workspace, 각 챗봇 폴더와 /shared는 workspace 멤버. 버전 핀은 루트에서 관리.

### AD-9 — 데이터 계약

- **Binds:** shared/data, 인덱싱 스크립트, shared/eval (FR-1~3, FR-10~14, NFR-2)
- **Prevents:** 번역·인덱싱·평가가 각자 임의 포맷을 읽어 재현성이 깨지는 것
- **Rule:**
  - `shared/data/hotpotqa_ko.json`: `[{"id", "question", "answer", "supporting_doc_ids": [], "difficulty"}]` [ASSUMPTION — 필드명]
  - `shared/data/docs_ko.json`: `[{"doc_id", "title", "content"}]` [ASSUMPTION — 필드명]
  - `difficulty` 값 집합 고정: `"easy" | "medium" | "hard"` (HotpotQA level 승계).
  - **answer-span 보존 불변식**: 번역 시 정답 문자열이 해당 supporting 문서 번역본에 부분 문자열로 존재해야 한다. 번역 파이프라인이 이를 검증하고 위반 건을 리포트한다(FR-2).
  - 번역은 1회 배치, 이 파일들이 이후 모든 단계(인덱싱·검색·평가)의 유일한 원천(FR-3).
  - 평가 결과는 `shared/eval/results/*.json` 로컬 파일 — DB 저장 안 함.
  - 평가 이음새 파일 계약(FR-10/12/14):
    - eval 수집 스크립트 → `shared/eval/results/responses-{run_id}.json` (질문·정답·4봇 봉투 전문)
    - Claude 채점 → `judgments-{run_id}.json` (질문 id별 4봇 판정: 정답/부분정답/오답 + 근거)
    - 리포트 스크립트 → `report-{run_id}.md` (+ 그래프 이미지)
    - eval 실행은 `--limit N` 옵션으로 문항 수 조절(FR-10).

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| 명명 | Python 폴더/파일 snake_case, API 필드 snake_case(봉투 그대로). 챗봇 폴더명은 CLAUDE.md의 4개 고정 |
| 데이터·포맷 | 응답 봉투(AD-4)와 데이터 파일(AD-9)이 유일한 교환 형식. 에러는 FastAPI 기본 JSON — UI는 비-200/타임아웃을 패널 에러로 처리 |
| 설정 | 실험 값은 /shared/config(AD-6), 비밀은 루트 .env(AD-7). 코드에 리터럴 금지 |
| 로깅 | 하위 질문(FR-6)·반복 판단(FR-7)은 봉투 필드 + 서버 stdout 로그 양쪽에 남긴다 |
| 상태 | 서버는 무상태 — 대화 기록·세션 저장 없음(UX 확정: 기록은 2차) |
| Git | 개발 중 feature 브랜치 허용, 완료 시 main 병합. 커밋 형식 `타입: 요약`(docs/git-commit-guide.md 준거) |

## Structural Seed

```text
chatbot_lab/
  plain-chatbot/          # 1단계: FastAPI 앱 (LLM 직접 호출)
  basic-rag-chatbot/      # 2단계: FastAPI 앱 (검색 1회 → 응답)
  langchain-rag-chatbot/  # 3단계: FastAPI 앱 (체인 + 하위질문 분해)
  langgraph-rag-chatbot/  # 4단계: FastAPI 앱 (StateGraph 루프, 최대 3회)
  shared/
    config/               # 공정성 파라미터 단일 정의 (AD-6) + settings 로더 (AD-7)
    schema/               # 응답 봉투 Pydantic 모델 (AD-4)
    data/                 # hotpotqa_ko.json, docs_ko.json, sample_questions.json (AD-9)
    db/                   # documents 스키마 SQL, match_documents 함수, 커스텀 리트리버 (AD-3)
    indexing/             # 임베딩+삽입 스크립트 — 유일한 쓰기 경로 (AD-3)
    eval/                 # 자동 평가 러너 + results/*.json (AD-9)
  comparison-ui/          # Next.js 16, 4패널 비교 화면 (UX EXPERIENCE.md)
  docs/
```

- 🎲 예시 질문 출처: comparison-ui는 /shared 스크립트가 생성하는 `shared/data/sample_questions.json`을 **빌드 시 정적 복사**로만 사용한다 (단일 소유자 /shared, UI의 백엔드 직접 조회 금지).

```mermaid
graph TB
  subgraph localhost
    UI["comparison-ui :3000"]
    P["plain :8001"]
    B["basic-rag :8002"]
    LC["langchain-rag :8003"]
    LG["langgraph-rag :8004"]
  end
  UI -->|"POST /ask 동시 4호출"| P
  UI --> B
  UI --> LC
  UI --> LG
  P --> OL[("Ollama llama3.1:8b + bge-m3")]
  B --> OL
  LC --> OL
  LG --> OL
  B --> SB[("Supabase documents / match_documents")]
  LC --> SB
  LG --> SB
```

LangGraph 루프(4단계, FR-7):

```mermaid
stateDiagram-v2
  [*] --> 검색
  검색 --> 판단: 컨텍스트 수집
  판단 --> 질의재작성: 부족 & 반복 < 3
  질의재작성 --> 검색
  판단 --> 답변생성: 충분 or 반복 = 3
  답변생성 --> [*]: iterations 포함 봉투 반환
```

## Capability → Architecture Map

| Capability | Lives in | Governed by |
| --- | --- | --- |
| FR-1~3 데이터 준비·번역 | shared/data + 준비 스크립트 | AD-9 |
| FR-4 Plain | plain-chatbot | AD-1,2,4,5,6 |
| FR-5 Basic RAG | basic-rag-chatbot | AD-1~6 |
| FR-6 LangChain RAG(하위질문) | langchain-rag-chatbot | AD-1~6 (sub_questions 필드) |
| FR-7 LangGraph 루프 | langgraph-rag-chatbot | AD-1~6 (iterations 필드, 최대 3회) |
| FR-8 동일 조건 | shared/config | AD-2, AD-6 |
| FR-9 HTTP API | 4개 앱의 POST /ask | AD-4, AD-5 |
| FR-10~14 평가 | shared/eval | AD-4, AD-9 |
| FR-15~17 비교 UI | comparison-ui | AD-4, AD-5 (패널 독립 도착·재시도는 UX 소관) |
| FR-18 공통 재사용 | shared/* | AD-1 |
| NFR-4 비밀 관리 | 루트 .env | AD-7 |

## Operational Envelope

- 로컬 전용(localhost). 배포·호스팅 없음(2차 범위), 인증 없음, 사용자 1인.
- 실행: 루트 스크립트 1개(`run_all`)로 4개 서버 + UI 기동 [ASSUMPTION].
- 외부 의존: Ollama(로컬), Supabase(원격 DB — 벡터 저장만). 유료 호출은 번역·채점의 Claude Code 세션에 한정(NFR-3).

## Deferred

| 결정 | 미룬 이유 |
| --- | --- |
| HNSW 인덱스 도입 시점 | 1~2천 문단에선 불필요(PRD addendum §5). 검색이 느려지면 그때 — 데이터 삽입 후 생성 |
| 배포/호스팅 | PRD 2차 범위 |
| 스트리밍 응답 | 봉투(AD-4)는 단건 JSON으로 충분. 도입 시 봉투 재설계가 필요하므로 지금 안 함 |
| 모델 교체 실험(EXAONE 등) | PRD 2차 범위 — AD-6 구조 덕에 config 1곳 교체로 가능 |
| 채점 루브릭 상세 | eval 구현 시 확정(addendum §4 참고, OQ-A와 함께) |
| 타임아웃 임계값 확정 | AD-6이 TIMEOUT_S=120 [ASSUMPTION]으로 UX 60초 가정을 대체 — LangGraph 실측 지연 보고 최종 확정 |

## Open Questions

- **OQ-A**: 채점 신뢰도 검증(사람 라벨 20~50개 대조)을 실제로 수행할지 — PRD OQ-2 미해소.
- **OQ-B**: 타임아웃 임계값 — AD-6의 TIMEOUT_S=120 [ASSUMPTION]을 실측 후 확정할지(Deferred 항목과 연동).
