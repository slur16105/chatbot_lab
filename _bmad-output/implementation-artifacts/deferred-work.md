# Deferred Work

## Deferred from: code review of 1-1-project-foundation-setup (2026-07-06)

- ROOT_DIR(.env 탐색)가 editable 설치 전제 — 배포 도입(2차 범위) 시 재검토
- 테스트/린트 도구 미도입 — 스파인 미결 항목, 필요 시 에픽 진행 중 결정

## 사용자 희망 보너스 과제 (1차 실험 완료 후)

- **직접 청킹 실습**: 사용자가 고른 임의 문서(PDF/블로그 등)를 여러 청킹 전략(고정 길이/문단/오버랩)으로 잘라 기존 documents 창고에 추가하고 검색 품질 비교 — 기존 인덱싱 스크립트 재사용, 단 1차 평가 실험 완료 전에는 창고에 혼입 금지(NFR-1). 확장 아이디어: metadata 꼬리표(출처/청킹전략) + match_documents filter로 문서 선택 검색, UI에 문서 선택 드롭다운 추가 — 같은 문서의 청킹 전략별 비교 실험 가능
