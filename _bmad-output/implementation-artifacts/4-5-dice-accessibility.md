---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.5: 🎲 예시 질문과 마무리 접근성 점검

Status: done

## Acceptance Criteria

1. 🎲 버튼 → 입력창 채우기만, 자동 전송 없음, 수정 가능 (UX-DR10)
2. 입력창·🎲·전송·참조 토글·다시 시도 전부 Tab 도달·Enter/Space 작동 (UX-DR8)
3. 포커스 링(coral 2px) 전 상호작용 요소
4. run_all이 UI까지 포함 기동 (AR-11)
5. EXPERIENCE Key Flow 1 수동 재현

## Dev Notes

- 🎲: sample_questions.json 빌드 시 정적 복사(scripts/copy-samples.mjs, prebuild) — AR-13 단일 소유자.
- 접근성: 전부 button 요소 + :focus-visible coral 2px — 구조적으로 충족, 실조작은 아침 확인.
- run_all --with UI 확장 구현됨. Key Flow 1 재현은 사용자 아침 시연 항목(스크립트로는 시각 요소 검증 불가 — 정직 기록).

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 검증 로그는 4.1 문서와 공통(빌드·SSR)·본 문서 노트 참조

### Completion Notes List

- AC-1: 🎲 채우기만(자동 전송 없음)·빈 샘플 가드. AC-4: run_all UI 포함 기동 실검증(:3000 200, SIGTERM 정리 포함).
- AC-2/3: 전 요소 button+form 구조 + :focus-visible coral 2px — 구조적 충족, 실조작(Tab/Enter/Space)은 아침 확인.
- **AC-5 충족(2026-07-07)**: 사용자가 실제 시연 수행 — 스크린샷으로 4패널 독립 도착·재검색 배지·하위질문 말풍선·참조 문서 토글·지표 칩 전부 작동 확인. 시연 중 개선 2건 반영(🎲 검증 세트 교체, 헤더 실험 조건 칩).

### File List

- comparison-ui/scripts/copy-samples.mjs / run_all.py / .gitignore

## Change Log

- 2026-07-07: 사용자 시연 확인 + 개선 2건(예시 질문 교체·조건 칩) 반영. Status → done.


- 2026-07-07: 구현+리뷰 반영 완료. Status → review.
