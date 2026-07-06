---
baseline_commit: badb8249ebc48706e39febb3db2f648007b457f8
---

# Story 3.4: 비교 리포트와 그래프

Status: in-progress

## Story

As a 제작자,
I want 4개 지표를 단계별로 비교하는 리포트와 그래프를,
So that "어느 단계부터 멀티홉이 풀리는가"를 눈으로 확인하고 결론을 쓸 수 있다.

## Acceptance Criteria

1. **Given** 지표 파일과 judgments-{run_id}.json **When** 리포트 스크립트를 실행하면 **Then** `report-{run_id}.md`에 4개 지표(정답률, recall, 응답 시간, 토큰)의 단계별 비교 표가 생성된다 (FR-14)
2. **And** 멀티홉 정답률 그래프 이미지(단계별 막대)가 생성·포함된다 (PRD 목표 2·성공 지표)
3. **And** 질문 유형별(bridge/comparison) 정답률 분해가 포함된다 (Epic 2 회고 수정 반영)
4. **And** NFR-5(모델 한국어 제약)가 리포트 해석 주석으로 명시된다

## Tasks / Subtasks

- [ ] Task 1: shared/eval/report.py — metrics-{run_id}.json + judgments-{run_id}.json 로드(run_id 일치 검증), 4지표 비교 표 md 생성
- [ ] Task 2: 정답률 막대 그래프 — 신규 의존성 없이 자체 SVG 생성(막대: 봇별 정답률, 부분정답은 옅은 스택). matplotlib 미도입 사유 기록
- [ ] Task 3: 유형별(bridge/comparison) 정답률 분해 표
- [ ] Task 4: 해석 주석 — NFR-5(llama3.1:8b 한국어 제약), partial/모수 불일치 경고 전파, 판정 표본 20건 첨부(OQ-A 방침)
- [ ] Task 5: 파일럿 데이터(16문항)로 실측 검증

## Dev Notes

- 정답률 = correct / (correct+partial+wrong) — no_answer는 분모 제외(인프라 실패), 별도 표기. partial 가중(0.5) 정답률도 병기 [ASSUMPTION].
- SVG 선택 근거: matplotlib 추가는 신규 의존성(멈춤 사유) — 막대 그래프는 손수 SVG로 충분, md에 이미지로 포함 가능. 필요 시 후속에서 교체 용이.
- run_id 일치: metrics와 judgments가 다른 run이면 중단(교차 오염 방지).

### References

- [Source: epics.md#Story 3.4(수정본) / PRD 목표 2·NFR-5 / rubric.md]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

### Completion Notes List

### File List
