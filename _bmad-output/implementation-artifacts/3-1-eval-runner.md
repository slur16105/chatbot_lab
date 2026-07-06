---
baseline_commit: b1e81e83e9b635e01c61732dd8c9df8f96bae037
---

# Story 3.1: 자동 수집 러너

Status: done

## Story

As a 제작자,
I want 평가 질문을 4개 챗봇에 자동으로 던지고 결과를 파일로 모으기를,
So that 수백 회 질의를 수작업 없이 재현 가능하게 돌릴 수 있다.

## Acceptance Criteria

1. **Given** 기동된 4개 챗봇과 hotpotqa_ko.json **When** `--limit N` 옵션으로 수집 러너를 실행하면 (FR-10) **Then** 질문 N개 × 4봇의 봉투 전문이 `responses-{run_id}.json`에 질문·정답과 함께 저장된다 (AR-10)
2. **And** 개별 호출 실패·타임아웃(TIMEOUT_S=120)은 해당 건만 실패로 기록되고 러너는 계속 진행한다
3. **And** 실행 중 진행 상황(n/N)이 표시된다
4. **And** 동일 입력 재실행 시 새 run_id로 저장되어 이전 결과를 덮어쓰지 않는다 (NFR-2)

## Tasks / Subtasks

- [x] Task 1: shared/eval/collect.py — --limit N, 질문마다 4봇 순차 호출(회고 액션 #4: 같은 봇 동시 금지 + 봇 간도 순차 = latency 왜곡 원천 차단), 진행률 n/N, 실패 건 기록 후 계속
- [x] Task 2: 결과 저장 shared/eval/results/responses-{run_id}.json — run_id는 타임스탬프 기반(중복 불가), 질문·gold(한국어)·type·4봇 봉투(또는 error) 포함
- [x] Task 3: 스모크 — --limit 2로 실측(4봇 기동 상태), 파일 스키마·실패 격리(1봇 강제 다운) 검증
- [x] Task 4: README 평가 섹션 시작

### Review Findings (2026-07-06)

- [x] [Review][Patch] 중간 저장 부재 — 100분 실행 중단 시 전량 소실(High) → 문항마다 원자 저장 + partial 플래그, Ctrl-C 시 부분 저장 후 exit 1
- [x] [Review][Patch] 행 걸린 봇 폭주 방어 없음(High) → 연속 3회 실패 서킷 브레이커(이후 스킵 기록)
- [x] [Review][Patch] "서버 전멸=exit 1" 문서-코드 불일치(High) → 사전 헬스체크(preflight)로 미기동 시 즉시 exit 1
- [x] [Review][Patch] 비dict JSON 응답 시 러너 크래시(Med) → isinstance 방어
- [x] [Review][Patch] 데이터 키 누락 시 수 시간 뒤 KeyError(Med) → 시작 전 전 문항 fail-fast 검증
- [x] [Review][Patch] 기타 — run_id에 PID(동시 실행 경합 제거), 에러 본문 1000자 보존, tz 포함 시각, --limit 초과 경고, difficulty 필드 보존(AD-9), NFR-2 표현을 "run 보존"으로 정정, gitignore 패턴 정리
- [x] [Review][기록] AC-2 문언(TIMEOUT_S=120) 대비 실제 read 상한은 ×12 — langgraph 최악 경로 정책, docstring에 공개

## Dev Notes

- AD-9: 결과는 shared/eval/results/*.json 로컬 파일, DB 저장 안 함. 봉투 전문 보존(이후 3.2/3.3이 재사용).
- 타임아웃: 요청당 httpx read는 langgraph 최악 경로 감안 TIMEOUT_S*12 (run_all과 동일 정책) — 단 AC-2의 "타임아웃 실패 기록"은 이 한도 초과 시 error로 기록.
- 회고 액션 #1: httpx 클라이언트 타임아웃 명시. #2: 파일 쓰기는 tmp→rename 또는 신규 파일만(덮어쓰기 없음 — run_id 신규 보장).
- 실패 기록 형식: {"error": "..."} — 3.2/3.3에서 해당 건 제외 처리 가능하게.
- results/는 gitignore 대상인지 확인(로컬 실험 산출물 — 커밋 안 함이 원칙, .gitkeep만).

### References

- [Source: epics.md#Story 3.1 / AD-9 / epic-2-retro 액션 #1·2·4]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- --limit 2 실측: 4봇 × 2문항 61초, 실패 0건, 스키마 검증 통과 (문항당 ~30초 → 전체 200문항 ≈ 100분 전망)
- 실패 격리 실증(우발): 서버 3개 미기동 상태 실행 → ConnectError 6건이 error로 기록되고 러너 완주(exit 0) — AC-2 실경로 확인
- 발견: run_all의 스테일 서버 가드가 잔존 uvicorn 상황에서 재기동을 정확히 차단(2.5 패치 실효 확인). lsof 다중 포트 정리는 pkill -f가 확실

### Completion Notes List

- **AC-1**: --limit N → responses-{run_id}.json에 질문·gold(한국어)·type·supporting_doc_ids·4봇 봉투 전문 저장.
- **AC-2**: 개별 실패는 {"error": ...} 기록 후 계속 — 미기동 서버 상황으로 실증.
- **AC-3**: 진행 n/N + 경과 초 + 누적 실패 출력.
- **AC-4**: run_id=타임스탬프, 기존 파일 존재 시 중단(덮어쓰기 불가), tmp→rename 원자 저장.
- 회고 액션 이행: #1 httpx 타임아웃 명시, #2 원자 저장, #4 완전 순차 호출(봇 간 병렬도 배제).
- results/는 gitignore(+.gitkeep) — 실험 산출물 비커밋 원칙(AD-9).

### File List

- `shared/eval/collect.py` (신규) — 수집 러너
- `.gitignore` (수정) — shared/eval/results/ 제외
- `shared/eval/results/.gitkeep` (신규)
- `_bmad-output/planning-artifacts/epics.md` (수정) — 3.4 AC 유형 분해로 수정(회고 액션 #3)
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정)

## Change Log

- 2026-07-06: Story 3.1 구현 완료 — 순차 수집 러너, 실패 격리 실증, --limit 2 스키마 검증. Status → review.
- 2026-07-06: 코드 리뷰 반영 — High 3건(중간 저장·서킷 브레이커·헬스체크) 포함 patch 다수. 재검증 통과. Status → done.
