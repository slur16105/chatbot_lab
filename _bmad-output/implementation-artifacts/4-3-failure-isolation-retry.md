---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.3: 실패 격리와 패널별 재시도

Status: in-progress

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

### Completion Notes List

### File List
