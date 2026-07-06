---
baseline_commit: e095ed535dbe837899a7c12a4455daf607aeb2a0
---
# Story 1.2: HotpotQA 서브셋 추출

Status: done

## Story

As a 제작자,
I want HotpotQA에서 멀티홉 질문 200개와 관련 문단을 추출해 표준 파일로 저장하기를,
So that 번역·인덱싱·평가가 하나의 원천 데이터를 공유한다.

## Acceptance Criteria

1. **Given** HotpotQA 공개 배포본 **When** 추출 스크립트를 실행하면 **Then** 멀티홉 질문 200개가 AD-9 스키마(id, question, answer, supporting_doc_ids, difficulty)로 `shared/data/hotpotqa_en.json`에 저장된다 (FR-1)
2. **And** 질문당 근거+방해 문단 약 10개가 doc_id·title·content 스키마로 **중복 없이** `shared/data/docs_en.json`에 저장된다
3. **And** difficulty 값은 easy|medium|hard만 존재한다
4. **And** 모든 supporting_doc_ids가 문서 파일에 실제 존재하는지 무결성 검증이 통과한다
5. **And** 같은 시드로 재실행 시 동일한 결과가 나온다 (NFR-2 재현성)

## Tasks / Subtasks

- [x] Task 1: 데이터 처리 의존성 추가 (AC: 1) — **사전 승인된 신규 의존성**
  - [x] 루트 pyproject에 `pandas`, `pyarrow` 정확 핀 추가 (parquet 로드용) + uv sync
- [x] Task 2: 추출 스크립트 `shared/data_prep/extract_hotpotqa.py` (AC: 1, 2, 3, 5)
  - [x] HF parquet 직접 로드: `https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/main/distractor/validation-00000-of-00001.parquet` (~27.5MB, datasets 라이브러리 불필요)
  - [x] 1회 다운로드 후 `shared/data/raw/`에 캐시 (raw/는 gitignore 기존 규칙으로 커밋 제외)
  - [x] 고정 시드(seed=42)로 200문항 샘플링 — **type(bridge/comparison) 비율 층화** (validation은 전부 hard이므로 level 층화는 무의미)
  - [x] 질문 레코드: {id, question, answer, supporting_doc_ids: [문서 title], difficulty: level, type} — type은 리포트 분석용 추가 필드(AD-9 additive 확장, Dev Notes 참조)
  - [x] 문서 레코드: context의 (title, sentences)를 문단 1건으로 — {doc_id: title, title, content: 문장 join}. **전 질문에 걸쳐 title 기준 중복 제거**
- [x] Task 3: 무결성 검증 (AC: 4)
  - [x] 스크립트 말미에 검증: supporting_doc_ids ⊆ docs의 doc_id 집합, 질문 수=200, difficulty enum, 실패 시 exit 1 (check_env 패턴 재사용)
- [x] Task 4: 인터랙티브 데이터 투어 — **사용자와 함께** (학습 실습)
  - [x] 샘플 멀티홉 질문 1~2개를 골라 질문→근거 문단 2개→방해 문단의 구조를 사용자와 함께 눈으로 확인
  - [x] "문단이 곧 청크"인 이 데이터셋의 특성과, 문단 크기가 검색에 주는 영향 설명
- [x] Task 5: README에 데이터 준비 섹션 추가 (NFR-2)
  - [x] 실행 명령, 캐시 위치, 라이선스 고지(CC BY-SA 4.0 — 번역·서브셋도 동일 조건 공유)


### Review Findings

- [x] [Review][Patch] 원자적 다운로드(tmp→rename)+httpx 타임아웃 [shared/data_prep/extract_hotpotqa.py]
- [x] [Review][Patch] 업스트림 리비전 고정(1908d6af) — main 의존 제거 [extract_hotpotqa.py]
- [x] [Review][Patch] 문장 결합 공백 정규화 — 붙음 18→16건(잔여는 전부 원본 내부 특성, Zion.T 등 정상 표기 포함) [extract_hotpotqa.py]
- [x] [Review][Patch] 동일 title·상이 content 충돌 감지 경고(현 샘플 0건) [extract_hotpotqa.py]
- [x] [Review][Patch] pandas/pyarrow → dev 그룹 이동(챗봇 런타임 의존성 분리) [pyproject.toml]
- [x] [Review][Patch] validate 확대: id 중복·멀티홉 근거≥2·빈 content·answer strip [extract_hotpotqa.py]
- [x] [Review][Patch] encoding=utf-8·후행 개행·indent=2, 에러 stderr 출력 [extract_hotpotqa.py]
- [x] [Review][Patch] 샘플링 배분량 가드(0≤n≤pool) [extract_hotpotqa.py]
- [x] [Review][Patch] README: 캐시 갱신법·difficulty=hard 명시, 수치 문구 완화 [README.md]

기각 3건: difficulty 상수화(이미 문서화된 스플릿 특성), README 수치 이중관리(리비전 고정으로 안정화됨), 사문 doc_id 중복검사(validate 개편으로 해소).

## Dev Notes

### 데이터 소스 (2026-07-06 웹 확인)

- **원본 URL 사망**: curtis.ml.cmu.edu 호스트 다운(2025-05경부터) — 원본 JSON 경로 사용 금지.
- **HF parquet가 표준 경로**: `hotpotqa/hotpot_qa` distractor/validation (7,405건, 게이트 없음). `pd.read_parquet(URL)` 한 줄 로드.
- **HF 스키마 주의** (원본 JSON과 다름): supporting_facts = `{"title": [...], "sent_id": [...]}` 병렬 리스트 dict, context = `{"title": [10개], "sentences": [[문장들]×10]}`. 원본 JSON 기준 예제 코드 혼용 금지.
- **level은 전부 hard** (validation) — AC-3의 enum 검증은 통과하지만 분포는 hard 100%. easy/medium 섞으려면 train split이 필요한데, 평가 표준은 validation이므로 유지. 리포트의 난이도 분해(FR-14)는 type(bridge/comparison) 분해로 대체 가능 — Story 3.4에서 결정.
- **type 분포**: bridge 5,918 / comparison 1,487 (≈80:20) — 층화 샘플링 기준.
- **라이선스**: CC BY-SA 4.0.

### 아키텍처 가드레일

- **AD-9**: 최종 산출(hotpotqa_ko/docs_ko)의 필드명은 데이터 계약 그대로. 이번 스토리는 영어 중간 산출(_en) — 같은 스키마 사용. `type` 필드는 additive 확장(기존 필드 불변, 소비자는 무시 가능) — 스파인 AD-9에 위배되지 않으나 완료 시 memlog에 기록할 것.
- **doc_id = 위키 문서 title 문자열** (질문 간 동일 문서 중복 제거의 자연 키). AD-3의 metadata.doc_id로 그대로 흘러감.
- **AD-1/FR-18**: 스크립트는 `shared/data_prep/`(신규 서브패키지 — Structural Seed에 없던 폴더이므로 __init__.py 포함해 추가, 완료 노트에 기록). 챗봇 폴더 건드리지 않음.
- **NFR-2**: seed 고정 + 정렬 순서 고정(질문 id 정렬)으로 결정론 보장. 대용량 원본은 raw/ 캐시(gitignore), 산출 JSON 2개는 커밋.

### 이전 스토리(1.1) 학습 사항

- uv workspace 동작 확인됨. 신규 의존성은 루트 pyproject에 정확 핀(== )으로 — pydantic-settings 열린 핀이 리뷰 지적됐던 전례.
- 검증 스크립트는 "항상 성공" 금지 — 실패 경로(exit 1) 필수 (1.1 리뷰 최다 지적).
- 콘솔에 비밀·대용량 내용 덤프 금지. 진행 상황은 간결히.
- zsh 워드 스플리팅 함정 — 셸 루프 대신 함수/파이썬 사용.

### Testing standards

- 전용 프레임워크 없음(스파인 미결). 검증 = Task 3 무결성 체크 + 동일 시드 2회 실행 diff 없음 확인.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.2]
- [Source: ARCHITECTURE-SPINE.md#AD-9, AD-3]
- [Source: HF hotpotqa/hotpot_qa distractor/validation — 2026-07-06 조사]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- uv add가 pandas/pyarrow를 >= 핀으로 추가 → == 정확 핀으로 즉시 교정 (1.1 리뷰 학습 반영)

### Completion Notes List

- 추출 결과: 질문 200건(bridge 160/comparison 40 — 원본 8:2 비율 유지, seed=42), 문단 1,996건(title 기준 중복 제거). 무결성 검증(근거 포함·enum·정답 비어있지 않음) + 2회 실행 diff 없음(재현성) 통과.
- difficulty는 validation 특성상 전부 "hard" — enum 검증은 통과, 리포트 분해는 type 기준 권장(Story 3.4 전달 사항).
- AD-9 additive 확장: 질문 레코드에 type 필드 추가(bridge/comparison). shared/data_prep/ 신규 서브패키지 추가(Structural Seed 외 — 사유: 데이터 준비 스크립트의 자리).
- Task 4 데이터 투어 수행: 멀티홉 구조(Fifteen→Taylor Swift 2홉)와 사전 청킹 특성을 사용자와 함께 확인. 사용자 후속 질문(직접 청킹 실습 가능성) → deferred-work.md 보너스 과제로 기록.

### File List

- pyproject.toml (수정 — pandas==3.0.3, pyarrow==24.0.0 추가)
- uv.lock (갱신)
- shared/data_prep/{__init__.py, extract_hotpotqa.py} (신규)
- shared/data/hotpotqa_en.json, shared/data/docs_en.json (신규 — 산출물)
- README.md (수정 — 데이터 준비 섹션)
- _bmad-output/implementation-artifacts/deferred-work.md (수정 — 청킹 보너스 과제)

## Change Log

- 2026-07-06: 코드 리뷰(3 레이어) — patch 9건 적용(원자적 다운로드·리비전 고정·공백 정규화·충돌 감지·의존성 분리·검증 확대 등), 데이터 재생성·재현성 재검증, status → done.
- 2026-07-06: Story 1.2 구현 완료 — HF parquet 추출·층화 샘플링·무결성 검증·데이터 투어. 전 AC 통과, status → review.
