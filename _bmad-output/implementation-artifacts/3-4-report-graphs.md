---
baseline_commit: badb8249ebc48706e39febb3db2f648007b457f8
---

# Story 3.4: 비교 리포트와 그래프

Status: done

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

- [x] Task 1: shared/eval/report.py — metrics-{run_id}.json + judgments-{run_id}.json 로드(run_id 일치 검증), 4지표 비교 표 md 생성
- [x] Task 2: 정답률 막대 그래프 — 신규 의존성 없이 자체 SVG 생성(막대: 봇별 정답률, 부분정답은 옅은 스택). matplotlib 미도입 사유 기록
- [x] Task 3: 유형별(bridge/comparison) 정답률 분해 표
- [x] Task 4: 해석 주석 — NFR-5(llama3.1:8b 한국어 제약), partial/모수 불일치 경고 전파, 판정 표본 20건 첨부(OQ-A 방침)
- [x] Task 5: 파일럿 데이터(16문항)로 실측 검증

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

- 최종 리포트(110문항): 정답률 24%→61%→55%→61%, recall 85%/82%/90%, latency 중앙 0.8s→3.3s→8.2s→12.8s, tokens_in 81→752→1,912→6,176
- 유형별: bridge 12%→56%→50%→58% / comparison 67%→79%→75%→71%
- 파일럿(16)→본(110) 2회 생성으로 파이프라인 재실행 검증

### Completion Notes List

- **AC-1**: 4지표 비교 표 + 경고 3종(partial·모수 불일치·모집단) 자동 전파.
- **AC-2**: 자체 SVG 막대(신규 의존성 0 — matplotlib 회피 사유 기록).
- **AC-3**: bridge/comparison 분해 — Epic 2 회고 수정(difficulty→유형) 이행.
- **AC-4**: NFR-5 해석 주석 + 판정 표본 20건 첨부.
- **핵심 관찰(리포트 데이터 기준)**: ① 최대 점프는 "검색 유무"(Plain 24%→Basic 61%). ② LangGraph는 recall 최고(90%)지만 정답률은 Basic과 동률 — 검색 개선이 8B 생성력 병목에 막힘. ③ bridge에서 Plain 12%로 붕괴 — 멀티홉이 기억만으로 안 되는 지점 실증. ④ 비용 사다리: 단계마다 지연·토큰 수 배 증가. 해석은 NFR-5(한국어 제약) 하의 상대 비교.

### File List

- `shared/eval/report.py` (신규) — report/accuracy-svg 산출물은 비커밋
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정)

## Change Log

- 2026-07-06: Story 3.4 완료 — 110문항 최종 리포트·그래프. Status → done.
