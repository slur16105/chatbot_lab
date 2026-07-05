# 입력 정합성 검토 — ARCHITECTURE-SPINE.md vs PRD/Addendum/EXPERIENCE

- 검토일: 2026-07-05
- 대상: `ARCHITECTURE-SPINE.md`
- 입력: `prd.md`, `addendum.md`(§5 Supabase 주의점, §6 이관 사항 포함), `EXPERIENCE.md`
- 전제(의도된 것으로 간주): 스파인은 간결체이며 근거는 memlog에 있음. PRD OQ-1/OQ-3는 AD-5/AD-3로 해소됨.

## 판정 요약

스파인은 입력의 핵심(공정성 단일 정의, pgvector 1024/cosine/match_documents, 봉투 단일화, 프로세스 격리, 무상태)을 대부분 정확히 흡수했다. 그러나 **평가 파이프라인과 UI 데이터 소스 쪽에서 조용히 떨어진 요구가 5건**, 경미한 누락이 다수 있다.

---

## A. 중대 갭 (구조에 영향)

### GAP-1. `references`에 `doc_id`가 없어 FR-11(recall@k)을 측정할 수 없다 — **가장 중요**

- PRD FR-11: "정답 근거 문단이 검색 결과 상위 k개 안에 포함된 비율(recall@k)".
- AD-9 데이터 계약은 `hotpotqa_ko.json`에 `supporting_doc_ids`, `docs_ko.json`에 `doc_id`를 정의했다.
- 그런데 스파인의 의존 규칙상 **eval은 챗봇을 HTTP 봉투로만 안다**(Python 임포트 금지). 봉투(AD-4)의 `references`는 `{"title", "content"}`뿐 — `doc_id`가 없다.
- 결과: eval이 `supporting_doc_ids`와 검색 결과를 대조할 방법이 제목 문자열 매칭뿐이며, 번역 후 제목 중복·변형 시 recall@k가 조용히 오염된다.
- **권고**: 봉투 `references`에 `doc_id` 필드 추가 (`{"doc_id", "title", "content"}`). AD-4 한 곳만 고치면 4개 앱·UI·eval이 함께 따라온다(스파인 구조의 장점을 그대로 활용).
- 부수 확인: FR-11의 "상위 k개"를 재려면 references가 "답변에 실제 인용된 문서"가 아니라 "검색된 상위 k개 전부"여야 한다. 봉투 필드 의미를 이 방향으로 명시할 것.

### GAP-2. 🎲 랜덤 질문 버튼의 데이터 소스가 미정 — UI가 예시 멀티홉 질문을 어디서 얻는가

- EXPERIENCE.md 확정 사항: 랜덤 버튼이 "예시 멀티홉 질문"으로 입력창을 채운다.
- 그 질문의 원천은 `shared/data/hotpotqa_ko.json`인데, 스파인 규칙상 comparison-ui(Next.js)는 챗봇 HTTP만 알고 Python/shared를 임포트할 수 없다. JSON 파일 직접 읽기(경로 결합)도, 별도 엔드포인트도, 하드코딩 목록도 스파인에 정의돼 있지 않다.
- **권고**: 셋 중 하나를 스파인 레벨에서 결정 — (a) 빌드 시 `hotpotqa_ko.json`에서 소량 샘플을 comparison-ui에 정적 복사(가장 단순, 의존 규칙 유지), (b) UI가 파일을 직접 읽음(의존 규칙에 예외 명시 필요), (c) 아무 챗봇 앱에 GET 엔드포인트 추가(봉투 외 API 증가). (a) 권장.

### GAP-3. FR-2 answer-span 보존 제약이 AD-9 데이터 계약에 빠짐

- PRD FR-2 + addendum §3: 번역 시 **정답 문자열이 번역된 문서 안에 그대로 존재**해야 하며, 이를 위해 질문+문서+정답을 한 프롬프트로 묶어 번역한다. 이 불변식이 깨지면 recall@k와 LLM 채점 모두 기반이 흔들린다.
- 스파인 AD-9는 "번역은 1회 배치"만 말하고 이 품질 불변식을 계약으로 못 박지 않았다. 번역 스크립트 구현자가 문서 단위로 따로 번역하면 조용히 깨진다.
- **권고**: AD-9 Rule에 "번역 후 `answer` 문자열이 해당 `supporting_doc_ids` 문서의 `content`에 부분 문자열로 존재해야 하며, 준비 스크립트가 이를 검증한다" 1줄 추가.

## B. 중간 갭 (규칙/관례 누락)

### GAP-4. Git 운영 규칙(addendum §6) 미반영

- addendum §6 이관 사항: "개발 중 feature 브랜치 사용 가능, 완료 시 main에 merge". CLAUDE.md는 "main 사용, 완료 단위 커밋 + `docs/git-commit-guide.md` 형식".
- 스파인의 Consistency Conventions에는 git 관례가 전혀 없다. 에픽/스토리 실행 시 에이전트가 브랜치·커밋 규칙을 각자 해석할 여지가 있다. (.env gitignore는 AD-7이 커버.)
- **권고**: Conventions 표에 1행 추가 — "Git: 커밋 형식은 docs/git-commit-guide.md, 완료 단위 main 커밋, feature 브랜치 허용".

### GAP-5. FR-10 "질문 개수 옵션" · FR-14 "리포트(표+그래프)"가 eval 구조에 미명시

- FR-10: 개발 중 10~20개 소량 / 본 실험 200개 — eval 러너의 필수 파라미터인데 스파인에는 "자동 평가 러너 + results/*.json"만 있다.
- FR-14: 4지표 비교 표·그래프, 특히 **멀티홉 정답률 그래프**(PRD 목표 2의 산출물)가 결과물로 요구되지만, 스파인 Structural Seed의 `shared/eval/`에 리포트 생성 산출물(예: `report.md`/그래프 파일)이 없다. `difficulty` 필드가 데이터 계약에 있는 이유(멀티홉 구분 축)도 연결이 안 보인다.
- **권고**: Capability Map의 FR-10~14 행 또는 AD-9에 "러너는 `--n` 샘플 옵션 필수, 리포트(표+그래프, 멀티홉 축은 difficulty 기준)는 results/에 생성" 명시.

### GAP-6. 스트리밍 Deferred가 UX 로딩 문구의 함의를 놓침

- EXPERIENCE.md 로딩 상태: "하위 질문 2개로 나눠서 찾아보는 중이에요" — **응답 도착 전에 실제 하위 질문 개수를 아는 것처럼** 읽힌다. 스파인 봉투는 단건 JSON이므로 중간 진행 정보는 전달 불가능하고, 스트리밍은 Deferred다.
- 이 긴장을 아무도 소유하지 않았다. UI 구현자가 "진행 상황 스트리밍이 필요하네?"라고 봉투를 확장하려 들 수 있다.
- **권고**: Deferred 표의 스트리밍 행에 1줄 보강 — "UX 로딩 문구는 봇별 **정적 카피**로 구현한다(실시간 진행 정보 아님). Flow 1의 '하위 질문 2개' 문구는 예시 연출". (aria-live polite는 응답 도착 시점 알림이므로 단건 JSON과 충돌 없음 — 추가 조치 불요.)

## C. 경미 (기록만)

1. **NFR-2 수작업 단계 README 기록**: `run_all` [ASSUMPTION]은 있으나 "수작업 단계는 README에 기록" 요구가 관례에 없음. 번역·채점(Claude Code 세션)이 바로 그 수작업 단계다 — 재현 절차 문서화 위치를 정해두면 좋음.
2. **NFR-5 해석 주의 기록**: "절대 정답률 해석 시 Llama 3.1 8B 한국어 약점을 함께 기록" — FR-14 리포트의 요구사항인데 스파인엔 없음. GAP-5 보강 시 함께 1줄.
3. **성공 지표 '결론 문서 1편'**: 코드 산출물이 아니므로 스파인 누락은 수용 가능. `docs/`가 존재하므로 위치 문제 없음.
4. **addendum §6 에픽/스토리 분해 원안**: 아키텍처 소관 아님 — `bmad-create-epics-and-stories` 단계 입력. 스파인 누락 정당.
5. **패널별 재시도 ↔ 무상태**: EXPERIENCE의 패널 단독 재시도·재전송 시 요청 교체는 서버 무상태(Conventions "상태" 행)로 성립 — **충족 확인**. 다만 "진행 중 요청 무시"는 클라이언트 측 AbortController 몫이라는 점은 UX [ASSUMPTION] 그대로 UI 구현 소관.
6. **addendum §5 검증**: 1024차원, cosine `<=>`/`vector_cosine_ops`, match_documents 시그니처 일치, 자체 테이블 생성 금지, HNSW 생략+삽입 후 생성 — **전부 AD-3/Deferred에 반영됨. 갭 없음.** post-filtering 행 부족 이슈도 HNSW 생략으로 자연 회피.
7. **타임아웃 60초**: OQ-B로 정직하게 열어둠 — 적절.
8. **Plain 힌트 말풍선**("기억으로만 대답했어요"): `references: []`로 UI가 추론 가능 — 봉투 변경 불요, 갭 아님.

## 우선순위 요약

| # | 갭 | 심각도 | 수정 위치 |
|---|---|---|---|
| 1 | references에 doc_id 부재 → recall@k 불가 | 높음 | AD-4 봉투 |
| 2 | 랜덤 질문 데이터 소스 미정 | 높음 | 의존 규칙/Structural Seed |
| 3 | answer-span 보존 불변식 누락 | 높음 | AD-9 |
| 4 | Git 운영 규칙 미반영 | 중간 | Conventions |
| 5 | eval 샘플 옵션·리포트 산출물 미명시 | 중간 | AD-9/Capability Map |
| 6 | 로딩 문구=정적 카피 명시 필요 | 중간 | Deferred(스트리밍) |
