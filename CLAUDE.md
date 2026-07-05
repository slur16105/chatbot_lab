# CLAUDE.md — chatbot_lab 프로젝트 컨텍스트

이 파일은 Claude Code가 매 세션 시작 시 읽는 프로젝트 안내서입니다. 반복 설명 없이 프로젝트 맥락을 파악하는 용도입니다.

## 프로젝트 한 줄 요약

RAG 아키텍처의 4단계 진화(Plain → Basic RAG → LangChain RAG → LangGraph RAG)를 한 저장소에서 직접 구현·비교하여, **"어떤 프레임워크가 언제 필요하고 언제 오버엔지니어링인지"** 를 실증적으로 판단하는 학습 프로젝트.

상세 배경과 계획: `docs/idea.md` 참조.

## 사용자 컨텍스트

- 사용자(Slur)는 **비개발자 수준의 쉬운 설명**을 선호한다. 진행 상황과 기술 개념은 전문용어를 풀어서 설명할 것.
- 모든 소통과 문서 출력은 **한국어**로 한다.

## 4단계 구성 (핵심 비교 포인트)

| 단계 | 폴더 | 동작 | 멀티홉 질문 대응 |
|---|---|---|---|
| 1. Plain | `/plain-chatbot` | 문서 없이 LLM 지식만으로 응답 | 불가 |
| 2. Basic RAG | `/basic-rag-chatbot` | 벡터 검색 1회 → 컨텍스트 삽입 → 응답 | 취약 |
| 3. LangChain RAG | `/langchain-rag-chatbot` | 체인으로 리트리버 모듈화, 하위 질문 분해 | 제한적 |
| 4. LangGraph RAG | `/langgraph-rag-chatbot` | 검색→판단→재검색 반복 루프 | 강함 ★ |

## 폴더 역할

```
/plain-chatbot            # 1단계
/basic-rag-chatbot        # 2단계
/langchain-rag-chatbot    # 3단계
/langgraph-rag-chatbot    # 4단계
/shared                   # 공용: 번역 데이터, translate.py, eval.py, utils
/comparison-ui            # 4개 챗봇 동시 질의 비교 화면 (Next.js)
/docs                     # 프로젝트 지식 (idea.md, 커밋 가이드 등)
/_bmad, /_bmad-output     # BMad 방법론 설정 및 산출물 (PRD, 아키텍처, 스토리)
```

- 브랜치 분리 대신 **폴더 분리**로 4개 버전을 동시 비교한다.

## 기술 스택

- **LLM**: Ollama 로컬 서빙 (모델 TBD, 제안: Llama 3.1 8B — 전 단계 동일 모델 고정)
- **임베딩**: Ollama + `bge-m3`
- **프레임워크**: LangChain, LangGraph
- **벡터 저장소**: TBD (FAISS / Chroma / Supabase pgvector)
- **비교 UI**: Next.js
- **데이터셋**: HotpotQA 한국어 번역 서브셋 (번역은 데이터 준비 시 1회만)
- **평가**: 검색 정확도, LLM 기반 의미 유사도 채점, 응답 시간, 토큰 사용량

## 개발 방법론 — BMad

이 프로젝트는 **BMad Method** 워크플로를 따른다 (PRD → UX → Architecture → Epics/Stories → Sprint → 구현).

- 산출물 위치: `_bmad-output/planning-artifacts`, `_bmad-output/implementation-artifacts`
- 작업 단계가 헷갈리면 `bmad-help` 스킬 실행
- 각 단계는 해당 전문 페르소나 에이전트(PM John, 아키텍트 Winston, UX Sally, 개발 Amelia, 라이터 Paige 등)를 호출해 진행한다.

## Git 규칙

- 커밋 메시지 규칙: `docs/git-commit-guide.md` 참조 (형식: `타입: 요약`)
- `main` 브랜치 사용, 완료 단위마다 커밋
- `.env` 등 비밀 정보는 절대 커밋하지 않는다 (.gitignore로 차단됨)
