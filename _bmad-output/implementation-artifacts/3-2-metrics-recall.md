---
baseline_commit: 1c4c70b49d2f39ebe18d1cb23b2cb9ba0d3103f8
---

# Story 3.2: 검색 정확도·지표 산출

Status: done

## Story

As a 제작자,
I want 검색 recall@k와 응답 시간·토큰이 챗봇별로 계산되기를,
So that 답변 품질 외의 정량 비교(정확도·비용)가 가능하다.

## Acceptance Criteria

1. **Given** responses-{run_id}.json **When** 지표 산출 스크립트를 실행하면 **Then** RAG 3종에 대해 supporting_doc_ids가 references에 포함된 비율(recall@k)이 계산된다 (FR-11, AD-4 모집단 기준)
2. **And** 챗봇별 latency_ms·tokens 평균/중앙값이 집계된다 (FR-13)
3. **And** Plain은 recall 대상에서 제외된다
4. **And** 산출 결과가 지표 파일로 저장되어 리포트 단계가 재사용한다

## Tasks / Subtasks

- [x] Task 1: shared/eval/metrics.py — 최신(또는 지정) responses 파일 로드, error 건 제외 집계
- [x] Task 2: recall 정의 2종 — 문서 단위 recall 평균(gold 중 회수 비율) + 전체 회수율(gold 전부 포함 문항 비율). RAG 3종만, plain 제외
- [x] Task 3: 봇별 latency_ms·tokens_prompt/completion 평균·중앙값 + 유형(bridge/comparison)별 분해(3.4 대비)
- [x] Task 4: metrics-{run_id}.json 저장(원자적) + 콘솔 표 출력, partial 파일이면 경고 표시
- [x] Task 5: 검증 — 수집 파일로 실측, 수기 계산 대조(소표본)

## Dev Notes

- recall 모집단 = 봉투 references(AD-4: 전체 검색 라운드 합집합) — langgraph는 재검색 포함이라 여기서 유리해질 수 있음(그게 비교 포인트).
- error 건은 해당 봇 집계에서 제외하고 별도 카운트(3.1 실패 격리와 짝).
- 회고 액션: 파일 갱신 읽기→쓰기, 저장 tmp→rename.
- 3.4 대비 type별 분해를 지표 파일에 미리 포함(리포트가 재계산하지 않게).

### References

- [Source: epics.md#Story 3.2 / AD-4 references 의미론 / AD-9]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- partial 파일(10/200) 실측: partial 경고 출력, recall 사다리 확인(basic 0.65 / langchain 0.80 / langgraph 0.75 — n=10 예비치)
- 수기 대조: 첫 문항 gold 2건 회수율 계산이 스크립트 출력과 일치
- classify 단위 검증 6케이스(오류 마커·정상 봉투·기형 3종·error 키 공존) 통과

### Completion Notes List

- **AC-1**: doc_recall(문서 단위 평균)+full_recall(전부 포함율), 모집단은 AD-4 references 합집합. k 절단 없음(검색단 top-k가 이미 반영 — 스파인 97행 의미론).
- **AC-2**: 4봇 latency/tokens 평균·중앙값·count.
- **AC-3**: plain은 recall 키 자체 없음, 표에 "(제외)".
- **AC-4**: metrics-{run_id}.json 원자 저장, by_type 분해 포함(3.4 재계산 불필요).
- **리뷰 반영(선적용)**: 기형 봉투 malformed 분류(크래시 대신 제외), 오류 마커 정밀 판별(set=={'error'}), 0값 vs None 표시 구분, 입력 예외 exit 1, mtime 최신 선택, recall 표본수 명시, 봇별 모수 불일치 경고(uneven_comparison).

### File List

- `shared/eval/metrics.py` (신규)
- `_bmad-output/implementation-artifacts/sprint-status.yaml` (수정)

## Change Log

- 2026-07-06: Story 3.2 구현+리뷰 반영 완료 — recall 2종·집계·유형 분해·기형 방어. partial 실측 검증. Status → done.
