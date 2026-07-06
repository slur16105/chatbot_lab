---
baseline_commit: cd5732c
---

# Story 2.5: 4개 챗봇 일괄 기동과 동일 조건 검증

Status: done

## Story

As a 제작자,
I want 명령 하나로 4개 서버를 켜고 같은 질문에 4가지 답을 받기를,
So that 비교 실험의 전제(동일 조건, 부분 격리)가 성립함을 확인한다.

## Acceptance Criteria

1. **Given** Story 2.1~2.4의 4개 앱 **When** run_all 스크립트(서버 4개 기동)를 실행하고 같은 질문을 4개 포트에 던지면 **Then** 4개 봉투가 각자의 방식(빈 references / 1회 검색 / 분해 / 반복)으로 돌아온다 (FR-9)
2. **And** 4개 앱이 동일한 config·프롬프트 베이스·리트리버 설정을 사용함이 확인된다 (FR-8/NFR-1)
3. **And** 서버 1개를 강제 종료해도 나머지 3개는 정상 응답한다 (FR-17 기반)
4. **And** README에 기동·질의 방법이 기록된다 (NFR-2)

## Tasks / Subtasks

- [x] Task 1: run_all.py (루트) — 4개 uvicorn 서브프로세스 기동(포트는 experiment 상수), Ctrl-C 시 전체 종료, --smoke 모드
- [x] Task 2: --smoke 모드 — 기동 대기 → 같은 질문 4포트 전송 → 단계별 봉투 형상 검증(plain refs==[], basic refs>0·subs==[], langchain subs≥1, langgraph iterations 기록) → 공정성 정적 검사 → plain 강제 종료 후 나머지 3개 정상 확인 → 전체 종료, exit 0/1
- [x] Task 3: 공정성 정적 검사 — 4개 앱 소스에 실험 리터럴(temperature/num_predict/프롬프트 문자열/포트 숫자) 부재 + shared 임포트 사용 확인 (NFR-1)
- [x] Task 4: README 기동·질의 방법

### Review Findings (2026-07-06)

- [x] [Review][Patch] **스테일 서버 검증 사고(Critical)** — 포트 선점 시 옛 프로세스의 200에 속아 구버전 코드를 검증 → 기동 전 포트 선점 검사(즉시 중단) + 대기 중 자식 사망 감지. 가짜 서버 선점 실험으로 가드 작동 실증.
- [x] [Review][Patch] SIGTERM 시 자식 4개 고아화 — SIGTERM 핸들러로 finally 정리 경로 유도(SIGKILL은 원리상 불가, 문서화).
- [x] [Review][Patch] check_envelopes KeyError 크래시 — 키 누락을 오류 리스트로 적재하는 get 헬퍼로 교체.
- [x] [Review][Patch] 공정성 검사 구멍 — dict 문법(options={"temperature":...}) 패턴 추가, top-k 숫자 오버라이드 패턴 추가, APP_SOURCES 하드코딩→패키지 glob(새 파일 자동 포함), RAG 3종의 shared 리트리버 임포트 확인 추가.
- [x] [Review][Patch] langgraph 게이트 항진 — refs>0·subs==[] 추가, basic에 1~TOP_K 상한 추가(1회 검색 단언).
- [x] [Review][Patch] ask()가 상태코드 삼킴 — (body, 사유) 반환으로 503/다운 구분 보고.
- [x] [Review][Patch] 스모크 모드 서버 로그 폐기 — 임시 디렉터리에 보존(경로 출력), wait_healthy sleep 위치 교정, 스모크 질문 sample_questions.json 로드(하드코딩 드리프트 제거).
- [x] [Review][Defer] 스모크 전체 wall-clock 예산 부재(이론상 요청당 read 1,440초) — 로컬 1인 실험실이라 수용. CI 도입 시 예산 상한 추가 — deferred

## Dev Notes

- 스파인 Operational Envelope: "루트 스크립트 1개(run_all)로 4개 서버 + UI 기동 [ASSUMPTION]" — UI는 Epic 4에서 추가, 지금은 서버 4개만.
- 부분 격리(FR-17)는 프로세스 분리로 구조 확보됨 — kill 테스트로 실증만.
- 포트·타임아웃은 experiment.py 상수 사용. 스모크 질문은 sample_questions 재사용.
- LangGraph 라운드가 길므로 --smoke의 요청 타임아웃은 2.4 스모크와 동일 정책(TIMEOUT_S×12).

### References

- [Source: epics.md#Story 2.5 / ARCHITECTURE-SPINE.md#Operational Envelope·AD-5·AD-6 / PRD FR-8·9·17, NFR-1·2]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- --smoke 실측: plain(refs 0, "정보를 찾지 못했습니다") / basic(refs 4, 정답) / langchain(refs 8, subs 2) / langgraph(refs 6, iters 1) — 같은 질문, 4가지 방식 실증
- 공정성 정적 검사 통과(리터럴 0건, 전 앱 shared 임포트), plain kill 후 3개 정상 응답

### Completion Notes List

- **AC-1 충족**: run_all --smoke가 같은 질문을 4포트에 전송, 단계별 봉투 형상(빈 refs/검색 1회/분해/반복) 하드 게이트 통과.
- **AC-2 충족**: 정적 검사 — 앱 소스 6개 파일에 temperature/num_predict/num_ctx/포트/프롬프트/모델명 리터럴 부재 + shared 임포트 확인 (NFR-1).
- **AC-3 충족**: plain 프로세스 kill 후 나머지 3개 정상 응답 — 프로세스 격리 실증 (FR-17).
- **AC-4 충족**: README 일괄 기동 절차 기록.
- run_all은 기본 모드(상주)와 --smoke 모드(자동 검증) 겸용. 포트·타임아웃은 experiment 상수만 사용.

### File List

- `run_all.py` (신규) — 일괄 기동 + --smoke 검증(봉투 형상·공정성 정적 검사·부분 격리)
- `README.md` (수정) — 일괄 기동 절차
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정) — 상태 전이

## Change Log

- 2026-07-06: Story 2.5 구현 완료 — run_all 일괄 기동, 4봉투 형상·공정성·부분 격리 검증 통과. Status → review.
- 2026-07-06: 코드 리뷰 반영 — Critical 1건(스테일 서버 가드) 포함 patch 7건, defer 1건. 포트 선점 실험·강화 스모크 재검증 통과. Status → done.
