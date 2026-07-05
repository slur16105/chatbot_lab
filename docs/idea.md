# RAG 4단계 비교 학습 프로젝트 — chatbot_lab

## 1. 프로젝트 개요

**프로젝트명**: `chatbot_lab`

**목적**: RAG 아키텍처의 단계별 진화(Plain → Basic RAG → LangChain RAG → LangGraph RAG)를 하나의 저장소 안에서 직접 구현하고 비교하여, 각 프레임워크/아키텍처가 "언제 필요하고 언제 오버엔지니어링인지"를 실증적으로 판단하는 감각을 기른다.

**배경**: 단순 문서 기반 QA는 Basic RAG 하나로 충분한 경우가 많다. LangChain/LangGraph는 이 태스크 자체를 위해 필요한 게 아니라, 각 프레임워크가 어떤 문제(체인 오케스트레이션, 반복적 판단/재검색 루프)를 해결하는지 몸으로 익히기 위한 의도적 학습 설계다.

**활용 목표**: 이 학습을 통해 얻는 "프레임워크 선택 판단력"은 AX 컨설팅 실무에서 클라이언트에게 적정 기술 스택을 제안하는 근거로 활용한다.

---

## 2. 4단계 구성

| 단계 | 폴더명 | 핵심 동작 | 멀티홉 질문 대응력 |
|---|---|---|---|
| 1. Plain | `/plain-chatbot` | 문서 없이 LLM이 학습된 지식으로만 응답 | 불가 |
| 2. Basic RAG | `/basic-rag-chatbot` | 질문 임베딩 → 벡터 검색 1회 → 컨텍스트 삽입 → 응답 | 취약 (검색 1회로 끝) |
| 3. LangChain RAG | `/langchain-rag-chatbot` | 체인 구조로 리트리버 모듈화, 하위 질문 분해 시도 | 제한적 개선 |
| 4. LangGraph RAG | `/langgraph-rag-chatbot` | 검색 → 판단(정보 충분?) → 재검색 반복 루프 (그래프 기반 상태 관리) | 강함 — 프로젝트의 핵심 비교 포인트 |

**기대하는 비교 결과**: 멀티홉 질문에서 Basic RAG는 낮은 정답률, LangChain RAG는 일부 개선, LangGraph RAG는 반복 검색 덕분에 정답률이 눈에 띄게 상승하는 그래프를 확보하는 것이 목표.

---

## 3. 기술 스택

- **LLM**: Ollama 로컬 서빙 — 모델명 **TBD** (제안: Llama 3.1 8B, 기준점으로 고정 후 아키텍처만 변경하며 비교)
- **임베딩**: Ollama + `bge-m3`
- **개발 도구**: Claude Code + BMAD 방법론 (PRD → ERD → Stories → Architecture)
- **프레임워크**: LangChain, LangGraph
- **답변 언어**: 한국어 (질문/문서/정답 전체 한국어 번역본 사용)
- **벡터 저장소**: **TBD** — FAISS / Chroma / Supabase pgvector 중 선택 필요
  - FAISS: 가장 가볍고 빠름, 학습용으로 무난
  - Chroma: LangChain/LangGraph 연동 예제 풍부
  - Supabase pgvector: 기존 스택(Supabase)과 통합, 배포까지 고려 시 유리

---

## 4. 데이터셋

**원본**: HotpotQA (영어, 스탠포드 공개 데이터셋)
- 멀티홉 질문 + 근거 문단(supporting facts) + 정답이 라벨링되어 있어 정량 평가에 적합

**한국어 전환 계획**:
1. HotpotQA 샘플 추출 (전체가 아닌 수백 건 단위 서브셋, 정확한 규모 **TBD**)
2. 질문(question) / 문서(context 문단) / 정답(answer) 전체를 한국어로 번역 — **데이터 준비 단계에서 1회만 수행**
3. 번역본만 이후 전체 파이프라인(인덱싱, 검색, 평가)에서 사용 — 매 요청 시 실시간 번역은 하지 않음 (속도 저하 + 비교 결과에 번역 품질 노이즈 유입 방지)
4. 번역 실행 방식 **TBD**: Ollama 로컬 배치 번역 vs Claude API 번역 (품질/속도 트레이드오프 고려)

**주의사항**: 번역 후 정답이 문서 내 표현과 정확히 일치하지 않을 수 있음 → 평가 방식을 문자열 매칭이 아닌 **LLM 기반 의미 유사도 채점**으로 전환 필요.

---

## 5. 프로젝트 구조 (모노레포, 폴더 기반)

```
/plain-chatbot
/basic-rag-chatbot
/langchain-rag-chatbot
/langgraph-rag-chatbot
/shared
  ├─ data/            # 번역된 HotpotQA 서브셋
  ├─ translate.py     # 번역 배치 스크립트
  ├─ eval.py          # 평가(검색 정확도, 답변 정확도) 스크립트
  └─ utils/
/comparison-ui         # 4개 챗봇 동시 질의 비교 화면 (Next.js)
```

- 브랜치 분리 대신 폴더 분리 채택 (4개 버전을 동시에 열어 비교하기 위함)
- 개발 중 feature 브랜치 사용은 가능하나, 완료 시 main에 폴더 구조로 merge

---

## 6. 비교 UI (`/comparison-ui`)

- 사용자가 질문 1개 입력 → 4개 백엔드 API(`/plain`, `/basic-rag`, `/langchain-rag`, `/langgraph-rag`)에 동시 호출
- 응답 결과를 나란히(side-by-side) 표시
- 추가 표시 정보: 응답 시간, 참조 문서(RAG 버전), 토큰 사용량

---

## 7. 평가 기준

- **검색 정확도**: 검색된 문단이 HotpotQA의 supporting facts와 일치하는지
- **답변 정확도**: LLM 기반 의미 유사도 채점 (정답과 생성 답변 비교)
- **응답 시간**: 단계별 latency 비교
- **토큰 사용량**: 단계별 비용/효율 비교

---

## 8. BMAD 적용 방향

- 프로젝트 전체 PRD 1개 + 4단계를 Epic 내 Story로 분리
- Story 1: Plain / Story 2: Basic RAG / Story 3: LangChain RAG / Story 4: LangGraph RAG / Story 5: 비교 UI
- Architecture 문서에 벡터 DB 스키마, 데이터 흐름 정리
- `CLAUDE.md`에 프로젝트 전체 컨텍스트 및 폴더별 역할 명시 (Claude Code 세션 반복 설명 방지)

---

## 9. 미정 사항 (TBD 체크리스트)

- [ ] 벡터 저장소 선택 (FAISS / Chroma / Supabase pgvector)
- [ ] LLM 모델 최종 확정 (Llama 3.1 8B 등)
- [ ] 번역 실행 방식 (Ollama 로컬 vs Claude API)
- [ ] HotpotQA 서브셋 규모 확정
- [ ] 답변 평가용 LLM 채점 기준 상세 설계
