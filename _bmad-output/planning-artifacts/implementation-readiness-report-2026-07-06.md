---
stepsCompleted: [1, 2, 3, 4, 5, 6]
documentsIncluded:
  prd: _bmad-output/planning-artifacts/prds/prd-chatbot_lab-2026-07-05/prd.md
  prdAddendum: _bmad-output/planning-artifacts/prds/prd-chatbot_lab-2026-07-05/addendum.md
  architecture: _bmad-output/planning-artifacts/architecture/architecture-chatbot_lab-2026-07-05/ARCHITECTURE-SPINE.md
  epics: _bmad-output/planning-artifacts/epics.md
  ux:
    - _bmad-output/planning-artifacts/ux-designs/ux-chatbot_lab-2026-07-05/DESIGN.md
    - _bmad-output/planning-artifacts/ux-designs/ux-chatbot_lab-2026-07-05/EXPERIENCE.md
---

# Implementation Readiness Assessment Report

**Date:** 2026-07-06
**Project:** chatbot_lab

## Document Inventory

| 유형 | 파일 | 상태 |
|---|---|---|
| PRD | prds/prd-chatbot_lab-2026-07-05/prd.md (+addendum.md) | final ✔ 단일본 |
| Architecture | architecture/architecture-chatbot_lab-2026-07-05/ARCHITECTURE-SPINE.md | final ✔ 단일본 |
| Epics & Stories | epics.md (에픽 4, 스토리 18) | steps 1–4 완료 ✔ 단일본 |
| UX | ux-designs/ux-chatbot_lab-2026-07-05/DESIGN.md + EXPERIENCE.md | final ✔ 페어 |

중복본(whole+sharded) 없음. 필수 문서 누락 없음.

## PRD Analysis

### Functional Requirements

FR-1: HotpotQA 멀티홉 서브셋 추출 — 평가 질문 200개, 질문당 근거·방해 문단 약 10개
FR-2: 질문·문서·정답 한국어 1회 배치 번역, 정답 표현 유지(묶음 번역), Claude Code 세션 처리
FR-3: 번역본 파일 저장·전 단계 재사용, 실시간 번역 금지
FR-4: Plain — 검색 없이 LLM 지식만으로 한국어 응답
FR-5: Basic RAG — 임베딩→Supabase 검색 1회→컨텍스트 삽입→응답
FR-6: LangChain RAG — 하위 질문 분해·각각 검색, 분해 목록 로그 기록
FR-7: LangGraph RAG — 판단·재검색 루프 최대 3회, 판단·횟수 로그 기록
FR-8: 4개 챗봇 동일 LLM·임베딩·벡터 저장소(Supabase pgvector)·데이터셋
FR-9: 각 챗봇 HTTP API 호출 가능
FR-10: 자동 평가 수집, 질문 개수 옵션(개발 10~20 / 본 실험 200)
FR-11: 검색 recall@k 측정
FR-12: 상위 모델 3단계 채점(정답/부분정답/오답+근거), Claude Code 세션
FR-13: 응답 시간·토큰 챗봇별 기록
FR-14: 4개 지표 비교 표·그래프 리포트, 멀티홉 정답률 그래프 포함
FR-15: 질문 1개 → 4개 API 동시 호출, 나란히 표시
FR-16: 응답 시간·참조 문서·토큰 표시
FR-17: 한 챗봇 실패·지연 시 나머지 3개 정상
FR-18: 공통 로직 /shared 1회 구현, 챗봇 폴더는 아키텍처 차이만
**Total FRs: 18**

### Non-Functional Requirements

NFR-1: 실험 공정성 — 조건 동일 고정·문서화 (최우선)
NFR-2: 재현성 — 스크립트 재실행 가능, 수작업 README 기록
NFR-3: 로컬 실행 — 추론 전부 로컬 무료, 유료는 1회성 번역·채점 한정
NFR-4: 비밀 정보 .env 관리·커밋 금지
NFR-5: Llama 3.1 8B 한국어 제약 명기 (2차 모델 비교 근거)
**Total NFRs: 5**

### Additional Requirements

- 범위: 2차 제외 항목(모델 비교, 배포, 규모 확대) 명확
- 반대 지표: 실험 편향 금지, UI 과투자 금지
- OQ-1(백엔드)·OQ-3(스키마)은 아키텍처에서 해소됨, OQ-2(채점 검증)는 Story 3.3에 배치됨
- addendum: 모델 근거, 데이터 규모, 번역·채점 설계, Supabase 주의점, 다운스트림 이관(§6)

### PRD Completeness Assessment

FR에 안정적 ID·검증 가능 문구, NFR 분리, 성공/반대 지표 존재. 리뷰 게이트 이력 있음(rubric 통과). 완전성 양호.

## Epic Coverage Validation

### Coverage Matrix

| FR | Epic 커버리지 | 상태 |
|---|---|---|
| FR-1 | Epic 1 / Story 1.2 | ✓ |
| FR-2 | Epic 1 / Story 1.3 | ✓ |
| FR-3 | Epic 1 / Story 1.3 (AC: 실시간 번역 부재) | ✓ |
| FR-4 | Epic 2 / Story 2.1 | ✓ |
| FR-5 | Epic 2 / Story 2.2 | ✓ |
| FR-6 | Epic 2 / Story 2.3 | ✓ |
| FR-7 | Epic 2 / Story 2.4 | ✓ |
| FR-8 | Epic 2 / Story 2.5 (+2.1 config 단일화) | ✓ |
| FR-9 | Epic 2 / Story 2.5 (+2.1~2.4 각 /ask) | ✓ |
| FR-10 | Epic 3 / Story 3.1 | ✓ |
| FR-11 | Epic 3 / Story 3.2 | ✓ |
| FR-12 | Epic 3 / Story 3.3 | ✓ |
| FR-13 | Epic 3 / Story 3.2 (수집은 3.1) | ✓ |
| FR-14 | Epic 3 / Story 3.4 | ✓ |
| FR-15 | Epic 4 / Story 4.2 | ✓ |
| FR-16 | Epic 4 / Story 4.2 (+4.4 참조 상세) | ✓ |
| FR-17 | Epic 4 / Story 4.3 (기반: 2.5) | ✓ |
| FR-18 | Epic 2 전반 (2.1 봉투·config, 2.2 리트리버 공유) + Story 1.1 | ✓ |

에픽에만 있고 PRD에 없는 FR: 없음 (AR/UX-DR은 아키텍처·UX 계약에서 추출된 별도 분류로 명시됨).

### Missing Requirements

없음.

### Coverage Statistics

- Total PRD FRs: 18
- FRs covered in epics: 18
- Coverage percentage: **100%**

## UX Alignment Assessment

### UX Document Status

Found — DESIGN.md + EXPERIENCE.md 페어 (status: final), 확정 시안 mockups/direction-friendly-chat.html 포함.

### UX ↔ PRD

- EXPERIENCE.md 커버리지 셀프체크가 FR-15/16/17, FR-6/7 표시 요구, 목표 3, 반대 지표(과투자 상한)를 명시적으로 매핑 — 정합 ✓
- UX가 PRD 밖에서 추가한 요구(🎲 버튼, 접근성 플로어, 봇 별명·톤): epics.md의 UX-DR1~10으로 전부 스토리화되어 추적 가능 ✓

### UX ↔ Architecture

- AD-4 봉투에 UX 매핑 명시(references→pill, sub_questions→말풍선, iterations→배지, metrics→푸터) — 정합 ✓
- 패널 독립 도착·패널별 재시도: UI가 4개 API 개별 fetch(AD-5 포트 분리) + 서버 무상태 규칙으로 지원됨 ✓
- 타임아웃: EXPERIENCE.md는 60초를 [ASSUMPTION]으로 두고 "임계값은 아키텍처에서 확정"으로 위임 → 스파인 AD-6이 TIMEOUT_S=120으로 확정·대체를 명시 — 위임 관계 성립, 충돌 아님 ✓ (구현 시 EXPERIENCE.md의 60초 예시 문구는 스파인 우선 원칙 적용)

### Warnings

없음. (경미: EXPERIENCE.md 본문 예시에 60초 수치가 남아 있으나 문서 자체가 아키텍처 위임을 명시했고 spines-win 규칙으로 해소됨)

## Epic Quality Review

### 구조 검증

- **사용자 가치**: 4개 에픽 모두 결과물 중심 목표 서술("완료 시 ~할 수 있다"). 기술 마일스톤형 에픽 없음 ✓
- **에픽 독립성**: Epic 1 단독 성립 / Epic 2는 1의 산출물만 사용 / Epic 3은 1·2 / Epic 4는 2(+1의 sample_questions) — 미래 에픽 요구 없음 ✓
- **전방 의존**: 18개 스토리 전수 검사 — 미래 스토리 참조 0건 ✓ (2.2→2.1, 2.3→2.2, 4.5→2.5 산출물 등 전부 후방 참조)
- **DB 생성 시점**: documents 테이블은 최초 필요 스토리(1.4)에서 생성, 1.1은 환경만 ✓
- **그린필드 셋업**: Story 1.1이 초기 셋업 담당(uv sync 검증 AC 포함) ✓
- **AC 품질**: 전 스토리 Given/When/Then, 에러 조건 포함(3.1 부분 실패 지속, 4.3 타임아웃/연결 거부), FR 참조 명시 ✓

### 발견 사항

🔴 Critical: 없음
🟠 Major: 없음
🟡 Minor (3건, 차단 아님):
1. Story 1.1·2.5는 직접적 사용자 가치가 약한 셋업/검증형 스토리 — 그린필드 관례상 허용 범위이며 각각 검증 가능한 AC 보유
2. Story 1.3·3.3은 Claude Code 세션 수동 단계 포함 — NFR-2 대응으로 "프롬프트/절차 문서화" AC가 있으나, 완전 자동 재실행은 아님을 스프린트에서 인지할 것
3. Epic 4의 UX-DR2(컴포넌트 8종)는 4.1~4.5에 분산 배치 — 커버리지는 충족하나 스토리별 컴포넌트 대응표는 스토리 파일 생성 시 구체화 권장

## Summary and Recommendations

### Overall Readiness Status

**READY** ✅

### Critical Issues Requiring Immediate Action

없음. Critical 0건 / Major 0건 / Minor 3건 (전부 비차단 — 스프린트·스토리 파일 단계에서 처리 가능).

### Recommended Next Steps

1. `bmad-sprint-planning` 실행 — epics.md 기반 스프린트 상태 문서 생성
2. Story 1.1부터 스토리 사이클 시작 (create-story → dev-story)
3. Minor 2번(수동 채점 단계)은 Story 3.3 착수 시 절차 문서화로 대응, Minor 3번(컴포넌트 대응표)은 Epic 4 스토리 파일 생성 시 구체화

### Final Note

본 점검은 4개 문서(PRD·UX·아키텍처·에픽) 교차 분석에서 3건의 경미한 참고 사항만 발견했다. FR 커버리지 100%, 전방 의존 0건, UX-아키텍처 정합 확인. 구현 진입 가능.

**Assessed by:** BMad Implementation Readiness Workflow, 2026-07-06
