# chatbot_lab — RAG 4단계 진화 비교 실험실

같은 질문에 대해 4가지 아키텍처(Plain → Basic RAG → LangChain RAG → LangGraph RAG)의 챗봇이 어떻게 다르게 답하는지 직접 비교하는 학습 프로젝트입니다. 상세 배경: `docs/idea.md`, 계획 문서: `_bmad-output/planning-artifacts/`.

## 🖼️ 화면으로 보는 4단계 (실제 캡처)

`comparison-ui` 비교 화면에서 **같은 질문 하나**를 4개 챗봇에 동시에 던진 실제 화면입니다. 예시 질문은 두 단계를 이어야 풀리는 **멀티홉(multi-hop) 질문**입니다:

> **"스트라이커 Frederico Chaves Guedes가 뛰었던 프로 축구팀의 속칭은 무엇인가?"**
> — ① 이 선수가 뛴 팀을 찾고 → ② 그 팀의 *속칭*까지 알아내야 정답. 한 번의 검색만으로는 부족한 질문입니다.

### 시작 화면 — 4개의 친구, 같은 질문

![시작 화면](docs/images/01-home.jpg)

- 화면의 **패널 4개가 곧 4단계 챗봇**입니다. 각 패널에 붙은 별명이 그 단계의 성격을 요약합니다 — Plain "기억력만 믿는 친구", Basic RAG "문서를 한 번 찾아보는 친구", LangChain "질문을 쪼개서 보는 친구", LangGraph ⭐ "확신할 때까지 다시 찾는 친구".
- 우측 상단 칩은 **모든 봇에 똑같이 적용되는 실험 조건**입니다(LLM `llama3.1:8b`, 임베딩 `bge-m3`, 데이터셋 HotpotQA-KO 1,996문단, top-k 4). 조건을 통일해야 "단계 차이"만 순수하게 비교됩니다.
- 아래 입력창에 질문을 넣고 **전송**하면 4봇에게 동시에 전달됩니다(🎲 랜덤 질문으로 예시를 채울 수도 있음).

### 4봇 동시 응답 — 이 한 장이 프로젝트의 결론

![4봇 동시 응답 비교](docs/images/04-compare-answered.jpg)

전송하면 4개 패널이 각자 계산을 끝내는 대로 **독립적으로** 결과를 채웁니다. 위 실제 캡처를 요약하면:

| 단계 | 답변 | 정오 | 응답시간 | 토큰 | 참조 |
|---|---|---|---|---|---|
| **Plain** | "그는 플루미넨스에서 뛰었습니다" | ❌ 환각 (틀린 팀) | 0.8초 | 92 | 0건 |
| **Basic RAG** | "Atlético Mineiro입니다" | 🔸 팀은 맞지만 *속칭*은 못 찾음 | 3.5초 | 664 | 4건 |
| **LangChain RAG** | "…팀에 대한 정보가 없습니다" | ❌ 하위질문으로 쪼갰으나 실패 | 15.2초 | 3,096 | 14건 |
| **LangGraph RAG ⭐** | "…속칭은 **\"수탉\"**입니다" | ✅ **완전 정답** | 35.3초 | 10,744 | 10건 |

**읽는 법:** 왼쪽에서 오른쪽으로 갈수록 "더 열심히 찾는" 구조입니다. Plain은 문서를 안 봐서 엉뚱한 팀을 지어냈고(환각), Basic은 문서를 한 번 봐서 팀 이름까진 맞혔지만 속칭까진 도달 못 했습니다. LangGraph만이 **"이 정보로 답이 되나?"를 스스로 판단하고 3번 다시 검색**해 속칭("수탉")까지 도달했습니다. 대신 시간·토큰(비용)은 Plain의 수십 배입니다 — **정확도와 비용의 맞교환**이 눈으로 보입니다.

> 여기 캡처는 이 질문 하나의 결과이며, 110문항 전체 집계는 아래 [최종 결과](#-최종-결과-2026-07-완결) 표를 보세요.

아래는 각 패널을 하나씩 확대해, 단계마다 **화면에 어떤 고유 신호가 뜨는지** 본 것입니다.

### 1단계 · Plain — 검색 없이 기억(모델 지식)만으로

![Plain 패널](docs/images/panel-plain.jpg)

- 문서 창고를 **전혀 조회하지 않고** LLM이 학습 때 외운 지식만으로 즉답합니다. 그래서 **가장 빠르지만(0.8초)** 사실이 틀려도 자신 있게 답하는 **환각(hallucination)** 이 나기 쉽습니다.
- 정직성 장치로 `🤔 문서를 찾아보지 않고 기억으로만 대답했어요` 힌트가 항상 붙습니다. 참조 문서 영역이 아예 없다는 점(다른 3봇과의 결정적 차이)도 확인할 수 있습니다.

### 2단계 · Basic RAG — 문서 창고를 "한 번" 검색

![Basic RAG 패널](docs/images/panel-basic.jpg)

- 답하기 **전에** 질문을 벡터로 바꿔 문서 창고에서 **관련 문단 4건(top-k)** 을 찾아와 근거로 삼습니다. 하단 `📄 참조 문서 4건`을 펼치면 실제로 인용한 문단 제목이 보입니다.
- 검색 한 번으로 "Atlético Mineiro"라는 팀 이름은 맞혔습니다. 하지만 질문이 요구한 *속칭*은 첫 검색 결과에 없어 거기서 멈췄습니다 — **단발 검색의 한계**를 보여주는 지점.

### 3단계 · LangChain RAG — 질문을 하위 질문으로 분해

![LangChain RAG 패널](docs/images/panel-langchain.jpg)

- LangChain 체인으로 복합 질문을 **여러 하위 질문으로 쪼갠 뒤** 각각 검색합니다. 화면의 `🔍 Vasco da Gama` `🔍 Flamengo` `🔍 Botafogo` `🔍 그의 경력` 말풍선이 바로 그 분해 결과입니다.
- 다만 이 사례에선 8B 모델이 만든 하위 질문의 방향이 어긋나(엉뚱한 팀들을 나열), 참조를 14건이나 모으고도 정답에 못 갔습니다 — **분해 품질이 곧 성능**임을 보여주는 실패 사례.

### 4단계 · LangGraph RAG ⭐ — 판단하고 다시 찾는 루프

![LangGraph RAG 패널](docs/images/panel-langgraph.jpg)

- 이 프로젝트의 **핵심 비교 포인트**입니다. 검색 후 **"이 정보로 답할 수 있나?"를 스스로 판단**하고, 부족하면 찾은 단서로 질의를 바꿔 **재검색**합니다(최대 3회). 답 위의 초록색 `🔄 재검색 3회` 배지가 실제로 루프가 3번 돌았음을 알려줍니다.
- 그 결과 다른 봇이 모두 놓친 **속칭 "수탉"** 까지 도달해 유일하게 완전 정답을 냈습니다. 대가는 시간(35.3초)과 토큰(10,744) — **첫 검색이 자주 실패하는 어려운 질문에서만 이 비용이 값을 한다**는 게 실험의 결론입니다.

### 참조 문서 펼치기 — "무엇을 근거로 답했나"

![참조 문서 펼침](docs/images/05-compare-refs-open.jpg)

- RAG 3봇(2·3·4단계)은 답변 아래 `📄 참조 문서 N건`을 펼쳐 **실제로 검색해 인용한 문단**을 확인할 수 있습니다(Plain은 검색을 안 하므로 이 영역이 없음). RAG의 핵심 가치인 **"근거를 댈 수 있다(추적 가능성)"** 를 눈으로 보여주는 부분입니다.
- 세 봇 모두 **같은 하나의 벡터 창고**를 검색하므로(공정성 원칙), 차이는 데이터가 아니라 **검색 전략**에서만 발생합니다.

---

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

해석 주의: llama3.1:8b는 한국어 특화 모델이 아니며(NFR-5), 절대값이 아닌 **단계 간 상대 비교**로 읽어야 함. 상세 리포트·판정 표본: `shared/eval/results/` (재현: 아래 평가 절차).

## 📚 학습 문서

실험하며 정리한 개념과 결론은 두 문서로 나눠 두었습니다:

- **[docs/learning-digest.md](docs/learning-digest.md)** — RAG의 본질·벡터DB·전체 플로우·Top-K·멀티홉·LangGraph를 언제 쓰나 등 **개념과 판단 기준** 정리 (15개 주제 + 다음 실험 아이디어).
- **[docs/learning-notes-epic3.md](docs/learning-notes-epic3.md)** — 평가 결과(110문항)를 둘러싼 **실측 Q&A와 후속 실험**(k=2, 하이브리드 검색, 비용 환산 등, §1~§15).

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
