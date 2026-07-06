---
baseline_commit: 673faeeb2e0e3da1abcfac6d6970bfd433b1cacc
---
# Story 1.3: 한국어 배치 번역과 정답 보존 검증

Status: done

## Story

As a 제작자,
I want 질문·문서·정답 전체를 한국어로 1회 번역하고 정답 표현이 문서에 보존됐는지 검증하기를,
So that 이후 실험이 번역 품질 노이즈 없이 공정하게 진행된다.

## Acceptance Criteria

1. **Given** Story 1.2의 영어 서브셋 **When** Claude Code 세션에서 배치 번역하면 **Then** `shared/data/hotpotqa_ko.json`·`docs_ko.json`이 AD-9 스키마로 생성된다 (FR-2)
2. **And** answer-span 검증 스크립트가 "정답 문자열이 supporting 문서 번역본에 부분 문자열로 존재"를 전 건 검사하고 위반 목록을 리포트한다
3. **And** 위반 건은 수정되어 최종 위반 0건 또는 잔여 위반이 사유와 함께 문서화된다
4. **And** 멀티홉 예시 질문 `sample_questions.json`이 생성된다 (AR-13)
5. **And** 실시간 번역 코드는 어디에도 존재하지 않는다 (FR-3)

## Tasks / Subtasks

- [x] Task 1: 번역 원칙 확정·문서화 — 고유명사(인명·지명·작품명)는 **원문 유지**(answer-span 보존의 핵심 전략), doc_id·title은 원문 유지(조인 키)
- [x] Task 2: 문단 1,996건 배치 번역 (병렬 서브에이전트, content만 한국어화)
- [x] Task 3: 질문·정답 200건 번역 — 번역된 supporting 문서를 컨텍스트로 제공, answer는 번역 문서 내 표현과 일치하도록
- [x] Task 4: 검증 스크립트 `shared/data_prep/validate_translation.py` — 스키마·answer-span 전 건 검사, 위반 시 exit 1 + 목록 리포트
- [x] Task 5: 위반 건 수정 재번역 → 재검증 (0건 또는 사유 문서화)
- [x] Task 6: `sample_questions.json` 생성(번역된 멀티홉 질문 중 시연용 선별) + README 갱신


### Review Findings

- [x] [Review][Patch] 정답 정밀도 복원 1건: 5a761e85 '캐나다'→'캐나다 British Columbia주' (문서 내 표현 실존)
- [x] [Review][Patch] 검증기 강화: 스키마 필드 가드(KeyError 방지)·질문 id 집합/중복·doc_id 리스트 중복·supporting 문서 실존 구분 보고·NFC 정규화·YESNO 변형(아니요/네)·문서 번역 누락 검사(내용=제목 예외)·sample_questions 무결성
- [x] [Review][Patch] README 정정: "정답 그대로 보존"→"한국어 문서 표현 채택, ko gold가 채점 기준" 명시, "200/200"→"190 검사+10 면제"
- [x] [Review][Patch] 미번역 의심 1건 조사 → 원문 자체가 제목뿐인 문서로 판명(데이터 정상), 검증기에 예외 규칙 반영
- [x] [Review][Patch] Bougainville 정답: ko가 영어 원본보다 정확(전체 제목) — 유지 결정 기록
- [x] [Review][Defer] 질문 문체 혼재(인가?/인가요?) — deferred-work.md, Epic 4 중 통일 검토
- [x] [Review][Defer] 채점 루브릭 전달 노트(ko gold·의미 축약 소수 건) — deferred-work.md → Story 3.3

기각 3건: en/ko gold 불일치 자체(정상 번역·ko가 기준), 짧은 정답 우연 일치 가능성(채점은 LLM 의미 판정이 최종 방어선), '5막' 단위 추가(의미 동일).

## Dev Notes

- **번역 주체**: Claude Code 세션 내 서브에이전트 배치 (FR-2 확정 사항, API 별도 결제 없음). 스크립트에 번역 API 호출 코드를 넣지 않는다(FR-3·NFR-3).
- **answer-span 전략**: HotpotQA 정답 대부분이 고유명사(인명·작품명·연도) → 고유명사 원문 유지 원칙이면 span이 자연 보존됨. 정답이 일반 명사구(yes/no, 서술)인 경우 번역 문서의 실제 표현을 정답으로 채택.
- **AD-9**: 필드명 고정. doc_id는 원문 title 그대로(1.2와 동일 키 — Supabase metadata.doc_id로 이어짐).
- **재현성(NFR-2)**: 번역은 1회성 수작업 공정 — 번역 원칙·배치 절차를 이 스토리 파일과 README에 기록하는 것으로 갈음(스파인 인지 사항).
- 이전 스토리 학습: 검증 스크립트 실패 경로 필수, utf-8·후행 개행·indent=2, 에러는 stderr.

### References

- [Source: epics.md#Story 1.3 / ARCHITECTURE-SPINE.md#AD-9 / addendum §3]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

### Completion Notes List

- 문단 1,996건: 병렬 서브에이전트 20팀(100건씩) 번역, 각 팀 자가 검증(건수·doc_id 집합·빈 내용) 통과 후 병합.
- 질문·정답 200건: 번역된 supporting 문서를 컨텍스트로 4팀(50건씩) 번역 — answer는 문서 내 표현과 일치하도록 강제, 각 팀 span 자가 검증 0위반.
- 독립 검증 스크립트(validate_translation.py) 전수 통과: 질문 200·문서 1996·answer-span 200/200 (예/아니오 예외 포함), 한국어 포함, doc_id 집합 일치. 최종 위반 0건 (AC-3).
- 번역 원칙: 고유명사 원문 유지(answer-span 보존 전략), doc_id·title 원문 유지(조인 키). README에 공정 문서화.
- sample_questions.json 10건 결정론적 선별(짧은 질문 순). 실시간 번역 코드 없음(FR-3) — 저장소 내 번역 API 호출 코드 부재.

### File List

- shared/data/hotpotqa_ko.json (신규 — 질문 200)
- shared/data/docs_ko.json (신규 — 문단 1,996)
- shared/data/sample_questions.json (신규 — 시연용 10)
- shared/data_prep/validate_translation.py (신규)
- README.md (수정 — 번역 공정·검증 문서화)

## Change Log

- 2026-07-06: 코드 리뷰(3 레이어+품질 표본 감사) — patch 5건 적용, 검증기 강화 후 재통과(190 span+10 면제), status → done.
- 2026-07-06: Story 1.3 구현 완료 — 배치 번역(24팀)·독립 전수 검증 통과, status → review.
