---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.4: 답변 상세 — 참조 문서·하위질문·재검색 배지

Status: done

## Acceptance Criteria

1. "📄 참조 문서 N건" 클릭 시 pill 펼침/접힘 — 기본 접힘, button+aria-expanded (UX-DR6)
2. LangChain 패널 sub_questions sub 말풍선 (UX-DR7)
3. LangGraph iterations>0 → "🔄 재검색 N회" 배지, 0이면 숨김 (UX-DR7)
4. Plain 힌트 말풍선 (UX-DR4)

## Dev Notes

- 구현: page.tsx done 분기 — 배지는 답변 위(DESIGN: 과정이 먼저), best 말풍선은 langgraph.
- 검증: 실봇 봉투로 SSR 아닌 CSR 동작 — 라이브 테스트에서 확인.

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 검증 로그는 4.1 문서와 공통(빌드·SSR)·본 문서 노트 참조

### Completion Notes List

- AC-1~4: 접기/펼치기(button+aria-expanded, 기본 접힘)·sub 말풍선·재검색 배지(0 숨김)·Plain 힌트 구현. 봉투 실데이터 연동은 4.2와 동일 경로 — 시각 확인 아침.

### File List

- comparison-ui/app/page.tsx

## Change Log

- 2026-07-07: 구현+리뷰 반영 완료. Status → done.
