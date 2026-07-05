# Addendum — chatbot_lab PRD 부록

PRD 본문에 넣기엔 기술적으로 깊지만, 아키텍처·구현 단계에서 필요한 근거 자료.

## 1. 모델 선택 근거 (2026-07 조사)

- **1차: Llama 3.1 8B 고정** — 학습 과제로 지정된 모델. 한국어 사전학습 비중이 낮아 한국어 생성 품질이 상대적으로 약함(알려진 제약, NFR-5).
- **2차 후보: EXAONE 3.5 7.8B** (LG AI Research) — 한/영 이중언어 특화, 32K 컨텍스트, Ollama 공식 라이브러리 `exaone3.5`. KMMLU·LogicKor 등 한국어 벤치마크에서 동급(<9B) 최고 성능 주장 (기술 리포트: arxiv.org/html/2412.04862).
- 차선: Qwen3 8B — CJK 다국어 강함. EEVE-Korean은 2024년 세대로 구식.

## 2. 데이터 규모 근거

- 소규모 RAG 평가 논문 관행: 100/500/1,000 샘플. 개인 프로젝트 적정선은 평가 질문 100~200개 (4개 시스템 × 200 = 800회 추론).
- 100개면 큰 차이는 잡히지만 작은 차이는 노이즈에 묻힘 → 최종 비교는 200개 권장.
- 인덱싱 문서: 질문당 supporting + distractor 약 10문단 → 총 1~2천 문단. 이 규모에서는 벡터 인덱스 없이도 검색 속도 충분.

## 3. 번역 방식 근거

- 프런티어 모델 ≫ 7~8B 로컬 모델 (번역 품질·일관성). QA 데이터셋 특유의 answer-span 일치(정답 문자열이 번역된 문서에 그대로 존재)를 8B가 자주 깨뜨림.
- 질문+컨텍스트+정답을 한 프롬프트에 묶어 번역해 용어 일관성 유지.
- 실행: Claude Code 세션 내 배치 처리(구독 요금 내, 추가 비용 없음).

## 4. LLM-as-judge 채점 설계

- 심판은 평가 대상보다 강한 모델 사용이 업계 표준 (같은 8B 채점 시 자기편향 + 판단력 부족).
- 참고 루브릭: RAGAS 4지표(faithfulness, answer relevance, context precision/recall). 간단 버전: 정답/부분정답/오답 3단계 + 판단 근거 서술.
- 신뢰도 검증: 사람 라벨 20~50개와 대조, 75~90% 일치 시 신뢰 가능 (→ PRD OQ-2).

## 5. Supabase pgvector + LangChain 주의점

- `SupabaseVectorStore`는 `documents` 테이블 + `match_documents` RPC 함수를 직접 SQL로 생성해야 동작. 컬럼명·시그니처 불일치 시 조용히 실패.
- 테이블 생성 시 `embedding vector(1024)` 명시 필수 — bge-m3는 1024차원 (기본 예제는 OpenAI 1536차원).
- bge-m3는 cosine 기준 → 거리 연산자 `<=>`와 opclass `vector_cosine_ops` 일치 필요.
- HNSW 인덱스 + 메타데이터 필터 조합 시 post-filtering으로 반환 행 부족 가능 (pgvector 0.8.0+ `hnsw.iterative_scan`으로 완화). 소규모에서는 인덱스 생략 가능.
- 인덱스는 데이터 삽입 후 생성이 빠름.

## 6. 다운스트림 전달 사항 (idea.md에서 이관)

- **에픽/스토리 분해 원안** (idea.md §8): 전체 PRD 1개 + Story 1: Plain / Story 2: Basic RAG / Story 3: LangChain RAG / Story 4: LangGraph RAG / Story 5: 비교 UI. `bmad-create-epics-and-stories` 단계에서 출발점으로 사용.
- **Git 운영 규칙** (idea.md §5): 개발 중 feature 브랜치 사용 가능, 완료 시 main에 폴더 구조로 merge. 폴더 분리는 4개 버전을 동시에 열어 비교하기 위한 학습 장치.
- **아키텍처 문서로 이관**: /shared 세부 구조, 벡터 DB 스키마, 데이터 흐름, 백엔드 프레임워크·포트 구성 (PRD OQ-1, OQ-3).
