---
baseline_commit: 007e938f5bcb8f0bf219179d8af3e5211bf4c0e0
---

# Story 3.5: TOP_K 대조 실험 — 검색을 조였을 때 프레임워크 격차가 벌어지는가

Status: done

## Story

As a 제작자,
I want TOP_K를 4→2로 조인 대조 실험(40문항)을,
So that "고급 오케스트레이션은 검색이 어려울 때 빛난다" 가설을 우리 데이터로 검증한다.

## Acceptance Criteria

1. TOP_K=2로 동일 파이프라인(수집→채점→지표→리포트) 재실행, 40문항
2. k=4(110문항) 결과와 비교 표 산출 — 특히 recall 변화와 bridge/comparison별 정답률
3. 예측 검증 기록: ① comparison에서 LangChain>Basic ② bridge에서 LangGraph>Basic ③ Basic recall 급락
4. 실험 후 TOP_K=4 원복 (실험 조건이 본선 설정을 오염시키지 않게)

## Dev Notes

- 배경·논리: docs/learning-notes-epic3.md §9. 사용자 결정: 40문항(방향 확인 목적 — 20%p 미만 차이는 판별 불가 감수).
- 유일한 변경: shared/config/experiment.py TOP_K=2 (AD-6 단일 정의라 4봇 동시 적용 — 공정성 유지).
- 채점: 동일 루브릭 v1, judge=claude-opus-4-8.

## Dev Agent Record

### Agent Model Used

claude-fable-5 (구현) / claude-opus-4-8 (채점)

### Debug Log References

- k=2 수집 40문항(실패 0) run 20260707-000148-26778, 채점 160건, judge_check 통과
- 동일 40문항 기준 k=4 대조 산출 (k=4 run의 부분집합)

### Completion Notes List

- **AC-1~3 충족**: 파이프라인 재실행 + 대조표 + 예측 검증 완료 — ② 확인(LangGraph 단독 선두 68%, 격차 +5→+11%p, 심지어 더 빠르고 쌈), ③ 부분 확인(Basic recall 82→71%), ① 반증(LangChain은 k=2에서도 최하 50%).
- **AC-4 충족**: TOP_K=4 원복 확인.
- 상세 해석: docs/learning-notes-epic3.md §9 실험 결과.

### File List

- `shared/config/experiment.py` (실험 중 임시 변경 → 원복, net 무변경)
- `docs/learning-notes-epic3.md` (수정) — §9 결과 추가
- 산출물: responses/judgments/metrics/report-20260707-000148-26778 (비커밋)

## Change Log

- 2026-07-07: 실험 완료 — 가설 방향 확인(루프는 검색이 어려울 때 값을 함), TOP_K 원복. Status → done.
