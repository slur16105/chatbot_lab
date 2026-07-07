---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.5: 🎲 예시 질문과 마무리 접근성 점검

Status: in-progress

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

### Completion Notes List

### File List
