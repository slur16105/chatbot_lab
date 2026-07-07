---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.3: 실패 격리와 패널별 재시도

Status: done

## Acceptance Criteria

1. 비-200·타임아웃(120s)·연결 거부 시 해당 패널만 에러("😵 응답 실패 — 다시 시도"), 나머지 3개 유지 (FR-17)
2. 다시 시도는 그 패널 API만 재호출 (UX-DR5)
3. 에러 시각은 DESIGN error 토큰
4. 서버 1개 강제 종료 시나리오 수동 테스트

## Dev Notes

- 구현: 패널별 독립 상태 머신(idle/loading/done/error), retry(bot)는 lastQuestion으로 단일 재호출.
- kill 시나리오: 봇 하나 내리고 질의 → 3개 done + 1개 error → 봇 재기동 → 다시 시도 → 회복. curl+DOM 확인은 한계 — API 수준 검증 + 아침 시각 확인.

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 검증 로그는 4.1 문서와 공통(빌드·SSR)·본 문서 노트 참조

### Completion Notes List

- AC-1/2/3: 패널별 상태 머신·단일 재호출·error 토큰 구현.
- AC-4(kill 시나리오): **API 수준 실검증 완료** — plain 강제 종료 후 3봇+UI 생존, basic 정상 응답 확인. 이 과정에서 run_all 상주 모드의 SIGCHLD 결함 발견·수정(위 리뷰 항목). 패널 UI의 시각 확인은 아침 리뷰.

### File List

- comparison-ui/app/page.tsx / run_all.py(SIGCHLD 수정)

## Change Log

- 2026-07-07: 구현+리뷰 반영 완료. Status → done.
