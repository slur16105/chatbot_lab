---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.2: 질문 전송과 4패널 독립 도착

Status: in-progress

## Acceptance Criteria

1. 전송 시 4개 API(:8001~8004) 동시 fetch, 각 패널 독립 도착 (FR-15, UX-DR5)
2. 로딩 중 타이핑 점 + 봇별 로딩 문구
3. 지표 푸터 ⏱·🎫(·📄) 봉투 metrics로 채움 (FR-16)
4. 새 질문 전송 시 이전 결과 전부 교체 (기록 없음)
5. 패널 도착 aria-live="polite" (UX-DR8)

## Dev Notes

- 구현: page.tsx ask() — Promise 4개 병렬, 세대 카운터로 재전송 시 낡은 응답 폐기(EXPERIENCE [ASSUMPTION] 확정), AbortSignal.timeout(120s).
- 검증: 봇 4종 기동 후 실제 질의 — 하이브리드 실험 종료 후 수행(실험 오염 방지).

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

### Completion Notes List

### File List
