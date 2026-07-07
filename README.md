# chatbot_lab — RAG 4단계 진화 비교 실험실

같은 질문에 대해 4가지 아키텍처(Plain → Basic RAG → LangChain RAG → LangGraph RAG)의 챗봇이 어떻게 다르게 답하는지 직접 비교하는 학습 프로젝트입니다. 상세 배경: `docs/idea.md`, 계획 문서: `_bmad-output/planning-artifacts/`.

## 🏁 최종 결과 (2026-07 완결)

HotpotQA 한국어 서브셋 110문항 × 4봇, llama3.1:8b(로컬) 기준. 채점: 상위 모델 의미 동일성(rubric v1).

| 단계 | 정답률 | bridge(멀티홉) | recall | 응답시간(중앙) | 입력 토큰 |
|---|---|---|---|---|---|
| 1. Plain | 24% | **12%** | — | 0.8초 | 81 |
| 2. Basic RAG | **61%** | 56% | 85% | 3.3초 | 752 |
| 3. LangChain | 55% | 50% | 82% | 8.2초 | 1,912 |
| 4. LangGraph | **61%** | 58% | **90%** | 12.8초 | 6,176 |

**"어떤 프레임워크가 언제 필요한가"에 대한 데이터의 답:**

1. **최대 격차는 프레임워크가 아니라 검색 유무** — 24%→61%. 특히 두 문서를 이어야 하는 bridge 질문에서 12%→56%.
2. **고급 오케스트레이션(LangGraph)은 조건부 가치** — 기본 조건(k=4)에선 Basic과 동률이면서 4배 느림. 그러나 검색을 조인 대조 실험(top-k 2)에선 68%로 단독 선두 — **첫 검색이 자주 실패하는 환경에서만 루프가 밥값을 한다.**
3. **생성 모델이 병목이면 검색 개선도 무력** — LangGraph recall 90%가 정답률로 전환되지 못함(8B 한계).
4. **질문 분해(LangChain)는 이 데이터에서 어느 조건에서도 열세** — 8B가 만드는 하위질문 품질이 병목.
5. (보너스) **순진한 하이브리드 검색은 역효과** — 무가중 RRF가 recall 82→71%로 악화. "하이브리드가 표준"은 튜닝된 하이브리드의 이야기.

해석 주의: llama3.1:8b는 한국어 특화 모델이 아니며(NFR-5), 절대값이 아닌 **단계 간 상대 비교**로 읽어야 함. 상세 리포트·판정 표본: `shared/eval/results/` (재현: 아래 평가 절차). 학습 과정 기록: `docs/learning-notes-epic3.md` (13절).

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
- `SUPABASE_URL` / `SUPABASE_KEY` — Supabase 프로젝트가 필요합니다. 프로젝트를 만든 뒤 Project Settings → API에서 URL과 키를 복사해 넣으세요. `SUPABASE_KEY`는 서버 전용 시크릿 키(`sb_secret_...`)를 씁니다(인덱싱이 쓰기 권한을 필요로 함). 아래 "인덱싱" 절차 참고.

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

## 인덱싱 (벡터 창고 적재)

번역된 문단 1,996건을 `bge-m3`로 1024차원 벡터로 만들어 Supabase에 적재합니다. RAG 챗봇 3종(2·3·4단계)이 **모두 이 하나의 창고**를 검색해 공정하게 비교합니다.

```bash
# 1) 스키마 생성 (최초 1회) — Supabase SQL Editor에 shared/db/schema.sql 내용을 붙여넣고 Run
#    (documents 테이블 + match_documents 함수 + pgvector 확장. 모두 재실행 안전.)

# 2) 임베딩 감 잡기 (선택, 학습용) — 문장 1개가 벡터로 바뀌는 모습·유사도 비교를 눈으로 확인
uv run python -m shared.indexing.embedding_demo

# 3) 문서 적재
uv run python -m shared.indexing.index_documents            # 증분: 빠진 문서만 채움 (기본)
uv run python -m shared.indexing.index_documents --rebuild  # 전체 재구축: 싹 지우고 다시

# 4) 스모크 테스트 — 한국어 질의로 관련 문단이 상위 4개 반환되는지 확인
uv run python -m shared.indexing.smoke_test
```

- **유일한 쓰기 경로**: 창고에 쓰는 건 `index_documents.py`뿐입니다(AD-3). 프레임워크가 자체 테이블을 만들게 두지 않습니다.
- **멱등**: 재실행해도 중복 삽입되지 않습니다. 증분 모드는 이미 있는 `doc_id`를 건너뛰고, 삽입은 `doc_id` 유일 제약에 대한 upsert입니다.
- **재번역했다면 `--rebuild`**: 증분 모드는 이미 있는 `doc_id`의 *내용 변경*(재번역 등)은 갱신하지 않고 건너뜁니다. 문단 내용을 바꿨다면 `--rebuild`로 다시 적재하세요(전량 재임베딩 후, 소스에 없어진 문서는 고아행으로 자동 삭제 — 삭제를 먼저 하지 않아 도중 실패해도 창고가 비지 않습니다).
- **스키마 불변식**: 임베딩 차원 1024(bge-m3), 코사인 거리(`<=>`), metadata 키 `{doc_id, title}` 고정, HNSW 인덱스는 이 규모(1,996건)에선 생략(AD-3 Deferred). 문서 식별자는 내부 bigint id가 아니라 `metadata.doc_id`입니다.
- **RLS 참고 (현재·향후 구조에선 조치 불필요 — 기록용)**: `documents` 테이블은 Row Level Security(행 단위 접근 문지기)를 켜지 않았습니다. 이 프로젝트는 **브라우저 → 챗봇 서버 → 창고** 구조라, 창고를 읽는 주체는 항상 서버 전용 시크릿 키(`sb_secret_...`)를 쥔 우리 서버입니다. 시크릿 키는 RLS를 우회하는 마스터키이고 바깥(브라우저)으로 나가지 않으므로 **RLS 없이도 안전**합니다.
  - **그냥 켜지 마세요 (함정)**: RLS를 켜면서 접근 정책을 하나도 안 만들면 *모든 접근이 차단*되어 인덱싱·검색이 전부 멈춥니다. Supabase advisor가 띄우는 "RLS disabled" 경고만 보고 덜컥 켜면 오히려 앱이 고장납니다.
  - **켜야 하는 유일한 경우 (현재 계획엔 없음)**: 훗날 챗봇 서버를 거치지 않고 **브라우저가 공개(anon) 키로 Supabase를 직접** 읽도록 설계를 바꾼다면, 그땐 공개 키가 노출되므로 반드시 RLS를 켜고 "읽기만 허용" 같은 정책을 함께 붙여야 합니다.

## 챗봇 실행

### 일괄 기동 (권장)

```bash
uv run python run_all.py           # 4개 서버 한 번에 기동 — Ctrl-C로 전체 종료
uv run python run_all.py --smoke   # 기동→같은 질문 4포트 검증→공정성·부분 격리 확인→종료
```

같은 질문을 4개 포트(8001~8004)에 던지면 단계별 차이가 봉투에 그대로 드러납니다: plain은 `references=[]`, basic은 근거 4건, langchain은 `sub_questions`, langgraph는 `iterations`.

### 1단계 Plain 챗봇 (:8001)

검색 없이 LLM 지식만으로 답하는 기준선입니다.

```bash
uv run uvicorn plain_chatbot.main:app --port 8001    # 서버 기동

# 질문 보내기 (별도 터미널)
curl -s http://localhost:8001/ask -H 'Content-Type: application/json' \
  -d '{"question": "대한민국의 수도는 어디인가요?"}'

# 스모크 테스트 (서버 떠 있는 상태에서)
uv run python plain-chatbot/smoke_test.py
```

### 2단계 Basic RAG 챗봇 (:8002)

Plain과의 차이는 하나 — **답하기 전에 문서 창고에서 관련 문단 4개를 검색해 근거로 사용**합니다. 응답의 `references`에 검색된 문단이 담깁니다.

```bash
uv run uvicorn basic_rag_chatbot.main:app --port 8002   # 서버 기동 (Ollama·Supabase 필요)

uv run python basic-rag-chatbot/smoke_test.py            # 스모크: gold 문서 포함 검증
```

### 3단계 LangChain RAG 챗봇 (:8003)

Basic과의 차이 — **복합 질문을 하위 질문으로 분해해 각각 검색**한 뒤 근거를 합쳐 답합니다(LangChain 체인). 분해 결과는 응답의 `sub_questions`와 서버 로그 양쪽에 남습니다.

```bash
uv run uvicorn langchain_rag_chatbot.main:app --port 8003

uv run python langchain-rag-chatbot/smoke_test.py        # 스모크: 분해≥2·gold 포함 검증
```

### 4단계 LangGraph RAG 챗봇 (:8004) ★ 핵심 비교 포인트

LangChain과의 차이 — 검색 후 **"이 정보로 답할 수 있나?"를 스스로 판단**하고, 부족하면 찾은 문서의 단서로 **질의를 바꿔 재검색**합니다(최대 3회). 재검색 횟수는 응답의 `iterations`에 기록됩니다.

```bash
uv run uvicorn langgraph_rag_chatbot.main:app --port 8004

uv run python langgraph-rag-chatbot/smoke_test.py        # 스모크: 재검색≥1 관찰 검증
```

- 모든 챗봇은 같은 응답 봉투(JSON)로 답합니다: `answer, references, sub_questions, iterations, metrics` — 정의는 `shared/schema/envelope.py` 1곳.
- 프롬프트는 전부 `shared/prompts/` 한 곳에 정의합니다(앱 로컬 프롬프트 금지).
- 실험 조건(모델·temperature·프롬프트·top-k 등)은 `shared/config/experiment.py` 1곳에서만 정의합니다(공정성 원칙 NFR-1). 앱 코드에 값을 직접 쓰지 않습니다.
- 포트 고정: plain 8001 / basic-rag 8002 / langchain-rag 8003 / langgraph-rag 8004 / UI 3000.

## 평가 파이프라인 (재현 방법)

```bash
uv run python run_all.py                      # 별도 터미널: 4봇+UI 기동
uv run python -m shared.eval.collect --limit 10   # 수집 (문항당 ~27초)
# 채점: judge_prep으로 입력 생성 → Claude Code 세션에서 rubric.md 기준 채점 → judge_check 검증
uv run python -m shared.eval.metrics          # recall·latency·tokens 집계
uv run python -m shared.eval.report           # 비교 리포트 + 정답률 SVG
```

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
