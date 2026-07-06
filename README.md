# chatbot_lab — RAG 4단계 진화 비교 실험실

같은 질문에 대해 4가지 아키텍처(Plain → Basic RAG → LangChain RAG → LangGraph RAG)의 챗봇이 어떻게 다르게 답하는지 직접 비교하는 학습 프로젝트입니다. 상세 배경: `docs/idea.md`, 계획 문서: `_bmad-output/planning-artifacts/`.

## 실행 준비 (최초 1회)

### 1. Ollama 설치와 모델 내려받기

```bash
brew install ollama            # 설치 (이미 설치되어 있으면 생략)
brew services start ollama     # 서버 상시 실행 (Ollama 앱을 설치했다면 이 줄 생략 — 앱이 자동 실행)
ollama pull llama3.1:8b        # 챗봇용 LLM (약 5GB)
ollama pull bge-m3             # 검색용 임베딩 모델 (약 1.2GB)
```

### 2. uv 설치와 파이썬 의존성 설치

```bash
brew install uv                # 설치 (이미 설치되어 있으면 생략)
uv sync                        # Python 3.13 + 모든 라이브러리 자동 설치 (버전 핀: pyproject.toml)
```

### 3. 환경설정 파일 만들기

```bash
cp .env.example .env           # 그다음 .env 를 열어 값 입력
```

- `OLLAMA_HOST` — 기본값 그대로 두면 됩니다.
- `SUPABASE_URL` / `SUPABASE_KEY` — Supabase 프로젝트가 필요합니다 (수작업 단계). **Story 1.4 진행 시 생성 방법을 안내**하므로 그 전까지 비워둬도 됩니다.

### 4. 설정 확인

```bash
uv run python -m shared.config.check_env
```

## 데이터 준비

```bash
uv run python -m shared.data_prep.extract_hotpotqa
```

- HotpotQA(HuggingFace `hotpotqa/hotpot_qa`, distractor/validation)에서 멀티홉 질문 200개 + 문단 1,996개를 추출합니다.
- 원본(27.5MB)은 `shared/data/raw/`에 1회 캐시되고(커밋 제외), 산출물 `hotpotqa_en.json` / `docs_en.json`은 커밋됩니다. 캐시를 갱신하려면 `shared/data/raw/hotpot_validation.parquet`을 지우고 재실행하세요.
- 업스트림 리비전과 시드가 고정되어 재실행해도 같은 결과가 나옵니다. 한국어 번역은 다음 단계에서 진행합니다.
- 이 스플릿의 난이도(difficulty)는 전부 "hard"입니다 — 비교 분석은 질문 유형(bridge/comparison) 기준으로 합니다.

### 한국어 번역 (1회 완료된 공정)

`hotpotqa_ko.json`(질문 200) / `docs_ko.json`(문단 1,996) / `sample_questions.json`(시연용 10)은 Claude Code 세션에서 배치 번역으로 1회 생성되었습니다 (실시간 번역 없음).

- 번역 원칙: 고유명사(인명·지명·작품명)는 원문 영어 유지, doc_id·title도 원문 유지(조인 키). **정답은 한국어 근거 문서의 표현을 기준으로 채택**되므로 영어 원본 정답과 문자열이 다를 수 있습니다(예: 'Rooster'→'수탉') — **이 프로젝트의 채점 기준(gold)은 한국어 정답**입니다.
- 검증: `uv run python -m shared.data_prep.validate_translation` — answer-span(정답⊂근거 문서 번역본) 190건 검사 + 예/아니오 10건 면제, id·스키마·번역 누락·샘플 무결성 포함 전 항목 통과.
- 재번역이 필요하면 배치 절차는 Story 1.3 문서(_bmad-output/implementation-artifacts/1-3-korean-translation-validation.md) 참조.
- 라이선스: HotpotQA는 **CC BY-SA 4.0** — 이 저장소의 서브셋·번역본도 동일 조건으로 공유됩니다.

## 폴더 구조

```
plain-chatbot/           1단계: LLM 지식만으로 응답
basic-rag-chatbot/       2단계: 벡터 검색 1회 → 응답
langchain-rag-chatbot/   3단계: 체인 + 하위질문 분해
langgraph-rag-chatbot/   4단계: 판단·재검색 루프 (핵심 비교 포인트)
shared/                  공용 코어: 설정·봉투 스키마·데이터·DB·인덱싱·평가
comparison-ui/           4개 챗봇 동시 비교 화면 (Next.js — Story 4.1에서 초기화)
```

기술 규칙(포트, 응답 봉투, 공정성 원칙 등)은 `_bmad-output/planning-artifacts/architecture/architecture-chatbot_lab-2026-07-05/ARCHITECTURE-SPINE.md` 참조.
