---
baseline_commit: f6706c8
---

# Story 2.4: LangGraph RAG 챗봇 — 판단·재검색 루프

Status: done

## Story

As a 제작자,
I want 정보가 부족하면 질의를 바꿔 재검색하는 LangGraph 챗봇을,
So that 이 프로젝트의 핵심 비교 포인트(반복 루프의 효과)를 실증한다.

## Acceptance Criteria

1. **Given** Story 2.2의 리트리버와 /shared/prompts의 판단·질의 재작성 프롬프트 **When** StateGraph(검색→판단→재작성→재검색, 최대 3회)로 langgraph-rag-chatbot 앱을 :8004에 띄우면 **Then** 판단 노드가 "충분"이면 답변 생성, "부족"이면 재검색하며 최대 반복 도달 시 수집된 컨텍스트로 답한다 (FR-7)
2. **And** iterations = 재검색 횟수(최초 검색 제외, 0 가능)로 봉투에 기록되고 각 반복의 판단이 stdout에 남는다
3. **And** langgraph.prebuilt를 사용하지 않는다 (AD-2)
4. **And** 멀티홉 스모크 질문에서 1회 이상 재검색이 관찰된다

## Tasks / Subtasks

- [x] Task 0: 준비 확인 — StateGraph 임포트, 창고, 재검색 유발 질문 확보(1회 검색으로 gold 누락되는 브리지형 — 5a7248665542990c210a40b1 확인됨)
- [x] Task 1: 판단·재작성 프롬프트 shared/prompts (JUDGE_PROMPT·REWRITE_PROMPT — 한 단어/한 줄 출력 강제)
- [x] Task 2: ChatOllama 팩토리 공용화 shared/llm.get_chat_ollama() — 2.3 chain._llm과 중복 예정이므로 AD-1 신호에 따라 shared로 이동, 2.3 리팩터
- [x] Task 3: StateGraph graph.py — 검색→판단→(재작성→검색)*≤3→답변. langgraph.prebuilt 금지. 토큰 전 호출 합산, stdout [판단]/[재작성] 로그
- [x] Task 4: FastAPI 앱 main.py :8004(PORT_LANGGRAPH_RAG) — 봉투(iterations 채움), 503 매핑(2.3 교훈: httpx.HTTPError+ConnectionError+ollama.ResponseError)
- [x] Task 5: 스모크 — 재검색 유발 질문에서 iterations≥1 하드 게이트, 합집합 무중복, 봉투 정합, 422, 판단 stdout
- [x] Task 6: README

### Review Findings (2026-07-06)

- [x] [Review][Patch] **sprint-status.yaml 소멸(치명)** — 갱신 코드의 open(w)-먼저-읽기 순서 버그로 0바이트化. git에서 복원 후 안전한 읽기→쓰기 순서로 재적용, 회고 action_items 5건 무사 확인. (구현자 실수를 리뷰가 커밋 전에 잡음)
- [x] [Review][Patch] 판단 파싱이 "부족" 리터럴만 인식 — "불충분"/"충분하지 않다"를 충분으로 오판(핵심 분기) [graph.py] — 부정 표현 4종 매칭 _judge_verdict로 교체 + 단위 검증.
- [x] [Review][Patch] 재작성 중복 질의·공회전 — 새 문서 0건이면 조기 답변(stalled 라우팅), 재작성 후보에서 기사용 질의 건너뜀·헤더 줄 제외·따옴표 제거 [graph.py]
- [x] [Review][Patch] _usage 중복(2.3·2.4) — shared/llm.extract_usage로 통합(AD-1), 양쪽 리팩터 후 회귀 통과.
- [x] [Review][Patch] 스모크 read 타임아웃이 최악 경로(직렬 12호출)보다 짧음 — TIMEOUT_S×12로 상향 [smoke_test.py]
- [x] [Review][Patch] 판단 로그에 컨텍스트 규모(문서 수·문자 수) 추가 — num_ctx 절단 사후 진단용 (AR-12 보강) [graph.py]
- [x] [Review][Patch] File List·Debug Log 부정확 표기 정정(experiment.py 미수정, stdout 육안 확인 명시) [스토리 문서]
- [x] [Review][Defer] 판단 컨텍스트 누적 성장(최대 16문서, 장문 편중 시 8192 초과 가능) — 로그로 관측 가능하게 함. 절단 관찰 시 NUM_CTX 상향 또는 컨텍스트 상한 검토 — deferred
- [x] [Review][Defer] iterations≥1 스모크 게이트의 LLM 의존(플레이키 가능성) — temp 0 + gold 누락 실측 케이스로 위험 낮음. 모델 교체 시 재평가 — deferred

## Dev Notes

- **AD-2**: StateGraph만, `langgraph.prebuilt` 금지. langgraph 1.2.7 핀 설치됨.
- **AD-4**: iterations = 재검색 횟수(rewrite→search 사이클 수, 최초 검색 제외). references = 전 라운드 합집합. tokens = 판단+재작성+최종 전 호출 합산.
- **AD-6**: MAX_ITERATIONS(=3)는 experiment.py에 이미 정의됨. 프롬프트는 shared/prompts.
- 판단 파싱: 출력에 "부족" 포함 → 재검색, 아니면 충분(모호 출력 시 루프 낭비 방지 쪽으로). 재작성 파싱: 첫 비어있지 않은 줄 1개.
- 2.3 교훈 적용: 타임아웃 client_kwargs, 503 3종 매핑, 숫자 시작 문장 보존 파싱, 튜플 메시지 직접 전달(LCEL 재포맷 금지).
- 스모크 케이스: 5a7248665542990c210a40b1 (Frederico → Cruzeiro/Atlético 속칭, 1회 검색 gold 누락 실측) — 재검색 동기가 실재.

### References

- [Source: epics.md#Story 2.4 / ARCHITECTURE-SPINE.md#AD-2,4,6 + LangGraph 루프 다이어그램 / 2-3 Review Findings]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 그래프 단독: Fred 질문 → [판단 0]부족 → [재작성]"Atlético Mineiro 축구팀의 속칭"(문서 단서 활용) → gold 문서 확보 → "Galos" 답변. iterations 3, gold 2/2 포함
- 재작성 프롬프트 1차본(제목만 제공)은 동어반복 질의 생성 — 문서 내용 제공 + 반복 금지 규칙으로 개선 후 단서 기반 재검색 확인
- 서버 스모크(:8004): iterations 3(≥1 게이트), 무중복 합집합 10건. 판단 stdout은 서버 로그 육안 확인(스모크는 HTTP 클라이언트라 stdout 미검증 — 리뷰 지적 반영해 표기 정정)
- 회귀: plain·basic·langchain 스모크(get_chat_ollama 공용화 영향권)·check_env 통과

### Completion Notes List

- **AC-1 충족**: StateGraph 검색→판단→재작성→재검색, 충분 or 상한(MAX_ITERATIONS=3) 도달 시 수집 컨텍스트로 답변.
- **AC-2 충족**: iterations=재검색 횟수(rewrite 시 증가, 최초 검색 제외) 봉투 기록 + [판단 N]/[재작성 N] stdout.
- **AC-3 충족**: langgraph.prebuilt 미사용 — StateGraph 노드·엣지 직접 정의.
- **AC-4 충족**: 브리지형 질문(1회 검색 gold 누락 실측)에서 재검색 3회 관찰, 재검색으로 gold 문서 확보 — 루프의 효과 실증.
- **핵심 실증**: 2.2가 못 찾던 Clube Atlético Mineiro 문서를 루프가 문서 단서(팀명)로 재검색해 찾아냄 → 정답 "Galos".
- get_chat_ollama() shared 공용화(AD-1 신호: 2.3과 중복 방지) — 3·4단계 동일 LLM 설정 보장, 2.3 리팩터 후 회귀 무파괴.
- 판단 모호 출력은 '충분' 취급(루프 낭비 방지), 재작성 실패 시 원 질문 폴백.

### File List

- `shared/prompts/__init__.py` (수정) — JUDGE_PROMPT·REWRITE_PROMPT 추가(재작성은 문서 내용 기반으로 개선)
- `shared/llm.py` (수정) — get_chat_ollama() 공용 팩토리 추가
- `langchain-rag-chatbot/langchain_rag_chatbot/chain.py` (수정) — 공용 팩토리 사용으로 리팩터
- `langgraph-rag-chatbot/langgraph_rag_chatbot/graph.py` (신규) — StateGraph 루프
- `langgraph-rag-chatbot/langgraph_rag_chatbot/main.py` (신규) — 4단계 FastAPI 앱(:8004)
- `langgraph-rag-chatbot/smoke_test.py` (신규) — iterations≥1 하드 게이트
- `README.md` (수정) — 4단계 실행 절차
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정) — 상태 전이

## Change Log

- 2026-07-06: Story 2.4 구현 완료 — StateGraph 판단·재검색 루프, 재검색 3회 실증(gold 회수), 스모크·전 앱 회귀 통과. Status → review.
- 2026-07-06: 코드 리뷰 반영 — 치명 1건(sprint-status 소멸 복원)·판단 파싱 강화·공회전 조기 종료·extract_usage 통합 등 patch 7건, defer 2건. 재검증(스모크 재실행: 답변 "수탉" 정답 스팬 일치, 3단계 회귀) 통과. Status → done.
