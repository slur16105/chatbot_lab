---
baseline_commit: badb8249ebc48706e39febb3db2f648007b457f8
---

# Story 3.3: LLM 채점 이음새

Status: in-progress

## Story

As a 제작자,
I want 정답과 챗봇 답변의 의미 동일성을 상위 모델이 채점한 결과를 표준 파일로 받기를,
So that 문자열이 달라도 공정한 정답 판정이 이뤄진다.

## Acceptance Criteria

1. **Given** responses-{run_id}.json **When** 채점용 입력을 생성하고 Claude Code 세션에서 채점을 수행하면 (FR-12) **Then** `judgments-{run_id}.json`에 질문 id별 4봇 판정(정답/부분정답/오답)과 근거가 저장된다 (AR-10)
2. **And** 채점 프롬프트(루브릭)가 파일로 문서화되어 재사용 가능하다 (NFR-2, addendum §4 기준)
3. **And** 판정 분포 요약(봇별 정답/부분/오답 수)이 출력된다
4. **And** 채점 신뢰도 표본 검증(사람 대조 20~50건) 수행 여부가 이 스토리에서 결정·기록된다 (OQ-A 해소)

## Tasks / Subtasks

- [ ] Task 1: 루브릭 `shared/eval/rubric.md` — 의미 동일성 기준(Epic 1 이월: gold는 한국어 정답 스팬, 의미 보존 축약·표기 변형 인정), 정답/부분정답/오답 3단계 + 근거 서술, error 건은 "미응답" 처리
- [ ] Task 2: `shared/eval/judge_prep.py` — responses → judge-input-{run_id}.json (id·질문·gold·4봇 답변 요약, 채점에 불필요한 references 본문 제외로 경량화)
- [ ] Task 3: 채점 수행 — Claude Code 세션(상위 모델=이 세션)이 루브릭대로 전 문항 채점 → judgments-{run_id}.json (스키마: run_id, judge, rubric_version, items[{id, verdicts{bot: {verdict, reason}}}])
- [ ] Task 4: `shared/eval/judge_check.py` — judgments 스키마 검증(전 문항·전 봇 커버, verdict 값 집합) + 봇별 분포 요약 출력
- [ ] Task 5: OQ-A 결정 기록 — 사람 대조 표본 검증 수행 여부

## Dev Notes

- addendum §4: 상위 모델 채점(자기편향 회피 — 평가 대상 llama3.1:8b보다 강한 모델 필수), 3단계+근거.
- **gold는 한국어 정답**(Epic 1 결정): 영어 원본과 문자열 다를 수 있음. 의미 동일성 기준 — 표기 변형(Taylor Swift/테일러 스위프트), 의미 보존 축약 인정.
- error/미응답 봇 판정은 "미응답"(오답과 구분 — 3.4에서 별도 표기 가능하게).
- 채점자 기록: judgments 파일에 judge 모델명 명시(재현성).
- OQ-A 방침(제안): 정식 통계 검증(사람 라벨 20~50건 대조) 대신, **판정 표본 20건을 리포트에 첨부**해 사용자가 직접 훑어보며 신뢰도를 가늠 — 1인 학습 프로젝트에서 비용 대비 합리적. [사용자 확인 없이 배치 진행 — 회고에서 재론 가능]

### References

- [Source: epics.md#Story 3.3 / addendum §4 / AD-9 / deferred-work.md(Story 3.3 채점 전달 노트)]

## Dev Agent Record

### Agent Model Used

claude-fable-5 (구현) / 채점: claude-opus-4-8 (이 세션)

### Debug Log References

### Completion Notes List

### File List
