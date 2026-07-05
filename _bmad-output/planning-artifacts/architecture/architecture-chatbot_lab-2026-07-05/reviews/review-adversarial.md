---
title: "ARCHITECTURE-SPINE 적대적 리뷰 — 규칙 준수 하에서의 비호환 빌드 공격"
type: adversarial-review
target: ../ARCHITECTURE-SPINE.md
reviewed: 2026-07-05
sources:
  - ../../../prds/prd-chatbot_lab-2026-07-05/prd.md
  - ../../../ux-designs/ux-chatbot_lab-2026-07-05/EXPERIENCE.md
verdict: "조건부 통과 — 골격(AD-1~8)은 견고하나, 봉투·데이터 계약의 의미(semantics)가 미정의라 '전원이 규칙을 지켰는데 지표가 비교 불능'이 되는 구멍이 5개 존재. 특히 H-1(recall@k 계산 불능)은 FR-11을 구조적으로 막는 치명 결함."
---

# 적대적 리뷰 — ARCHITECTURE-SPINE.md

**공격 방법**: 스파인의 모든 AD를 문자 그대로 준수하는 가상의 개발 단위 2개를 한 단계 아래에서 구성하고, 그 둘이 만나는 접점(공유 데이터 형태, 엔티티 소유권, 지표 정의)에서 비호환이 발생하는지 검증했다. 발견된 각 쌍(pair)은 스파인이 닫아야 할 구멍이다.

이 프로젝트의 선언된 최대 실패 모드는 "실험 편향"(AD-6, PRD 반대 지표)이다. 따라서 심각도 기준은 **"이 구멍이 4단계 비교의 공정성·비교가능성을 깨는가"**로 잡았다.

---

## H-1 [치명] — `references`에 문서 ID가 없어 recall@k(FR-11)를 계산할 수 없다

**공격 쌍**: `langgraph-rag-chatbot` 개발자 vs `shared/eval` 개발자

**시나리오**:
- eval 개발자는 AD-4의 규칙 "eval은 이 봉투만 안다"를 문자 그대로 지킨다. FR-11(recall@k)을 계산하려면 "검색된 문서"와 `hotpotqa_ko.json`의 `supporting_doc_ids`를 대조해야 하는데, 봉투의 `references`는 `{"title", "content"}`뿐이고 **`doc_id`가 없다**. eval 개발자가 할 수 있는 유일한 방법은 title/content 문자열 매칭인데, 번역된 한국어 제목의 사소한 차이·중복 제목·잘린 content(챗봇이 UI 표시용으로 content를 요약·절단해도 AD 위반이 아님)로 매칭이 조용히 틀어진다.
- 동시에 챗봇 개발자 쪽도 규칙 위반 없이 이를 악화시킬 수 있다: AD-4는 `references`가 **무엇의 목록인지** 정의하지 않는다. "최종 답변에 실제 인용된 문서"로 해석해 3건만 넣어도, "전체 검색 결과"로 해석해 넣어도 봉투 스키마는 통과한다.
- 결과: **recall@k가 계산 불능이거나, 계산되더라도 4개 앱이 서로 다른 모집단을 보고한 값이라 비교가 무의미**하다. FR-11·FR-14(그래프)가 구조적으로 죽는다.

**더 깊은 문제 — k의 모집단**: LangChain은 하위질문 2개 × top-k, LangGraph는 최대 3회 반복 × top-k를 검색한다. recall@k의 "상위 k개"가 (a) 1회 호출의 k인지, (b) 전체 검색 합집합인지, (c) 최종 references 목록인지에 따라 3개 RAG의 recall이 완전히 다른 지표가 된다. Basic RAG 개발자는 (a), LangGraph 개발자는 (b)로 구현해도 둘 다 스파인 준수다 — 그런데 이 지표는 PRD 목표 2("단계별 정답률·검색 차이 그래프")의 심장이다.

**닫는 방법 (AD-4 강화 + 신설)**:
- `references` 항목에 `doc_id`(AD-9의 `docs_ko.json.doc_id`와 동일 키공간) 필수 추가: `{"doc_id": "str", "title": "str", "content": "str"}`.
- `references`의 의미를 고정: **"해당 요청에서 수행된 모든 검색 호출의 결과 문서 합집합, doc_id 기준 중복 제거, 검색 도착 순서 유지"**. UI 표시용 절단·요약 금지(표시는 UI가 알아서 자름).
- recall@k 정의를 스파인에 명문화: "recall@k = supporting_doc_ids ⊆ references[:?] 여부"가 아니라, **검색 호출 1회당 k는 AD-6의 top-k로 고정하되, recall 판정 모집단은 references 전체(합집합)로 하고, 검색 호출 횟수를 함께 보고**(LangGraph의 반복이 recall을 올리는 것 자체가 실험의 관찰 대상이므로 합집합이 맞다 — 대신 호출 횟수가 봉투에 남아야 해석 가능. `iterations`·`sub_questions` 길이가 그 역할).

---

## H-2 [높음] — `metrics`의 측정 정의 부재: latency 구간과 tokens 합산 규칙

**공격 쌍 1 (latency)**: `plain-chatbot` 개발자 vs `langgraph-rag-chatbot` 개발자 vs `comparison-ui` 개발자
- AD-4는 `latency_ms`가 **어느 구간을 누가 측정하는지** 말하지 않는다. plain 개발자는 "LLM 호출 시간"만 재고(임베딩·검색이 없으니 자연스러움), langgraph 개발자는 `/ask` 핸들러 전체를 잰다. 둘 다 준수. 그런데 이러면 Basic RAG의 임베딩+검색 시간이 포함/누락되는지가 앱마다 갈리고, **단계 간 응답 시간 비교(FR-13, 지표 푸터 FR-16)가 오염**된다.
- UI 개발자 쪽 분기: UX Flow의 "⏱ 2.1초"를 봉투의 `latency_ms`로 채울 수도, 자기 fetch 타이머로 채울 수도 있다(네트워크·직렬화 포함 여부가 달라짐). eval은 봉투 값을 쓴다면, **UI 캡처 화면의 숫자와 평가 리포트의 숫자가 같은 질문에서 다르게 찍힌다** — 포트폴리오 캡처(PRD 목표 3)와 리포트(FR-14)가 서로 모순되는 산출물이 된다.

**공격 쌍 2 (tokens)**: `langchain-rag-chatbot` 개발자 vs eval 개발자
- LangChain 단계는 LLM을 최소 2회+ 호출한다(하위질문 분해 1회 + 답변 생성 1회). LangGraph는 판단·재작성까지 반복당 2~3회. `tokens_prompt/completion`이 **최종 답변 호출만인지, 모든 호출의 합산인지** 미정의. "최종 호출만"으로 구현하면 LangGraph의 실제 비용(반복 루프의 대가 — PRD가 측정하려는 바로 그것)이 지표에서 사라진다. 두 구현 모두 봉투 스키마를 통과한다.

**닫는 방법 (AD-4에 측정 계약 추가)**:
- `latency_ms` = **서버 측, `/ask` 핸들러 진입~봉투 직렬화 직전까지의 벽시계 시간**. 측정 코드는 `/shared`의 미들웨어/데코레이터 1개로 구현, 4개 앱 공용(측정 방식 자체를 단일 소유로).
- `tokens_*` = **해당 요청에서 발생한 모든 LLM 호출의 합산**(Ollama `prompt_eval_count`/`eval_count` 누적). 임베딩 호출은 제외(전 단계 동일 조건이 아니므로 제외임을 명시).
- UI·리포트는 **봉투의 `latency_ms`만** 표시한다(자체 타이머 금지)를 Consistency Conventions에 추가.

---

## H-3 [높음] — `documents.metadata`와 `doc_id↔id` 매핑의 소유자가 없다

**공격 쌍**: `shared/indexing` 스크립트 개발자 vs `shared/db` 커스텀 리트리버 개발자 (같은 /shared 안에서도 충돌 가능)

**시나리오**:
- AD-3는 테이블 스키마(`id bigint PK, content, metadata jsonb, embedding`)를 고정했지만 **`metadata`의 키를 정의하지 않았다**. 인덱싱 개발자는 `{"title": ..., "source": "hotpotqa"}`를 넣고, 리트리버 개발자는 `metadata->>'doc_id'`와 `metadata->>'title'`을 읽어 봉투 `references`를 만든다 — doc_id가 없으니 런타임에야 깨지거나, 조용히 빈 값이 나간다. 둘 다 AD-3 문면 준수.
- `docs_ko.json`의 `doc_id`(AD-9)와 `documents.id bigint`(AD-3)는 **타입도 이름도 다르다**. doc_id가 문자열이면 bigint PK에 못 들어가고, 매핑 테이블/규칙의 소유자가 없다. H-1의 doc_id 왕복(인덱싱→검색→봉투→eval 대조)이 이 지점에서 한 번 더 끊어진다.
- `match_documents(query_embedding, match_count, filter)`의 `filter` 인자도 타입·의미 미정의 — 한 개발자는 jsonb containment, 다른 개발자는 무시. 시그니처는 같은데 계약이 다르다.

**닫는 방법 (AD-3·AD-9 연결 강화)**:
- `metadata` 필수 키 고정: `{"doc_id": str, "title": str}` — `docs_ko.json`의 필드를 그대로 운반. `doc_id`는 **문자열**로 통일하고 `documents.id`(bigint)는 내부 서러게이트 키일 뿐 외부 노출 금지라고 명시.
- doc_id의 유일한 정의처는 `docs_ko.json`이고, 인덱싱→metadata→references→eval 대조까지 **같은 문자열이 무변형으로 왕복**한다는 문장을 AD-9에 추가.
- `filter`는 1차 범위에서 **항상 `{}`(미사용)**로 고정하거나 인자 자체를 제거.

---

## H-4 [높음] — 리트리버 소유권 경계: AD-1(폴더 완결)과 AD-3(shared 리트리버)·AD-6(공정성) 사이의 틈

**공격 쌍**: `basic-rag-chatbot` 개발자 vs `langchain-rag-chatbot` 개발자

**시나리오**:
- AD-1은 "각 단계의 핵심 흐름(체인/그래프 정의)은 각 폴더에서 완결"이라 하고, Structural Seed는 커스텀 리트리버를 `shared/db`에 둔다. 그렇다면 LangChain의 `BaseRetriever` 어댑터, 검색 후처리(스코어 임계값 컷, 중복 제거, 컨텍스트 문자열 포맷팅)는 핵심 흐름인가 공용인가? — 스파인은 답하지 않는다.
- basic-rag 개발자는 shared 리트리버를 그대로 쓰고, langchain 개발자는 "체인 정의는 폴더 완결"을 근거로 자기 폴더에 `match_documents`를 직접 호출하는 래퍼를 만들면서 유사도 0.5 미만 컷을 추가한다. AD-6가 고정한 것은 top-k뿐이므로 **스코어 임계값·중복 제거·컨텍스트 조립 포맷은 앱마다 달라도 규칙 위반이 아니다.** 그런데 이것들은 temperature만큼이나 검색 품질을 좌우한다 — NFR-1("이 프로젝트 최대 실패 모드")이 뒷문으로 뚫린다.

**닫는 방법 (AD-6 확장 + AD-1 경계 명문화)**:
- AD-6의 고정 목록에 추가: **유사도 임계값(1차는 "없음"으로 고정), 검색 결과 중복 제거 규칙, 컨텍스트 조립 템플릿(문서→프롬프트 삽입 포맷)**.
- AD-1에 경계 문장 추가: "검색 실행·후처리는 `shared/db`의 리트리버 함수 1개만 사용한다(호출은 폴더에서, 구현은 shared에서). 폴더가 소유하는 것은 **언제·몇 번·어떤 질의로 검색하고, 결과를 어느 시점에 답변 생성에 넘기는가**라는 오케스트레이션뿐이다."

---

## H-5 [중간] — `iterations`의 의미 충돌: "총 검색 횟수" vs "재검색 횟수"

**공격 쌍**: `langgraph-rag-chatbot` 개발자 vs `comparison-ui` 개발자

**시나리오**:
- AD-4는 `iterations`를 정의 없이 두었다. langgraph 개발자가 그래프 루프 횟수(첫 검색 포함, 1~3)를 넣는 것은 자연스러운 구현이다. UI 개발자는 UX 규칙대로 `"🔄 재검색 N회"` 배지에 그 값을 넣고 **"0이면 숨김"** 처리한다. 그러면 (a) 첫 검색만으로 끝난 경우 배지가 "재검색 1회"로 거짓 표시되고, (b) 값이 절대 0이 되지 않아 숨김 규칙이 죽은 코드가 된다. UX Flow 6의 "재검색 2회"(=총 3회 검색)와 어긋난다.
- 부수 모호점: LangChain 앱은 `iterations`에 무엇을 넣는가? "해당 없으면 0"이라지만, 하위질문 2개로 2회 검색한 것을 2로 넣어도 문면 위반이 아니다 — UI엔 LangChain 패널에 배지가 없으니 안 보이지만 eval 리포트에는 오염된 값이 남는다.

**닫는 방법 (AD-4 필드 사전 추가)**:
- `iterations` = **"재검색 횟수 = 총 검색 루프 수 − 1, LangGraph 전용, 그 외 앱은 항상 0"**. 범위 0~2(최대 반복 3회 기준)를 명시.
- 같은 사전에 `sub_questions` = "LangChain 전용, 분해가 안 일어났으면 빈 배열, 그 외 앱은 항상 빈 배열"도 함께 못 박는다.

---

## H-6 [중간] — `difficulty` 값 집합 미정의로 "멀티홉 정답률 그래프"(FR-14)의 축이 사람마다 다르다

**공격 쌍**: 데이터 준비(번역) 스크립트 개발자 vs `shared/eval` 리포트 개발자

**시나리오**:
- AD-9의 `hotpotqa_ko.json`에 `difficulty` 필드가 있지만 값 집합이 없다. 번역 개발자는 HotpotQA 원본의 `level`(easy/medium/hard)을 그대로 넣는다. 리포트 개발자는 PRD 목표 2의 "멀티홉 질문 정답률 그래프"를 그리려고 `difficulty == "multihop"`을 필터한다 → 그래프가 빈다. 혹은 각자 다른 기준으로 "멀티홉 서브셋"을 골라 **핵심 산출물 그래프의 모집단이 재현 불능**이 된다(NFR-2 위반이 조용히 발생).

**닫는 방법 (AD-9 강화)**:
- `difficulty`의 값 집합을 열거형으로 고정하고(예: HotpotQA `level` 그대로 `"easy"|"medium"|"hard"`), **멀티홉 판별은 difficulty가 아니라 `supporting_doc_ids` 길이 ≥ 2로 정의**한다고 명시 — HotpotQA는 전 질문이 2홉이므로 사실상 전체가 멀티홉임을 데이터 계약에 기록(그래프의 축은 단계별 비교이지 난이도 필터가 아님을 확정).

---

## H-7 [낮음] — 🎲 예시 질문의 데이터 소스: comparison-ui가 shared/data에 닿을 경로가 없다

**공격 쌍**: `comparison-ui` 개발자 vs `shared/data` 소유자

- UX는 🎲 버튼이 "예시 멀티홉 질문"을 채운다고 확정했는데, 질문의 원천인 `hotpotqa_ko.json`은 Python 영역이고 스파인 규칙상 UI는 챗봇 HTTP만 안다. UI 개발자가 질문 10개를 하드코딩하면 규칙 준수지만, 데이터 재번역·교체 시 UI만 옛 질문을 들고 드리프트한다. 두 소유자가 같은 엔티티(예시 질문 목록)를 각자 들게 된다.
- **닫는 방법**: 사소하니 결정만 기록하면 된다 — (a) UI 빌드 시 `shared/data`에서 JSON을 정적 복사하는 스크립트 1개(소유자는 shared), 또는 (b) "예시 질문은 UI 하드코딩 10개, 데이터셋과의 동기화는 보장하지 않음"을 명시적 [ASSUMPTION]으로 승격. 어느 쪽이든 무언의 이중 소유만 없애면 된다.

## H-8 [낮음] — 에러·타임아웃 봉투의 반쪽 정의

- Consistency Conventions가 "에러는 FastAPI 기본 JSON"이라 했지만, eval 러너의 타임아웃(미정)과 UI의 60초(OQ-B)가 **따로 놀 수 있다** — eval은 120초로 기다려 성공 처리한 질문을 UI 시연에선 실패로 본다. 리포트와 시연 화면의 불일치는 H-2와 같은 계열. OQ-B 확정 시 "**타임아웃 값도 AD-6의 /shared/config에 두고 UI(env로 주입)·eval이 같은 값을 읽는다**"를 함께 결정할 것.

---

## 종합 판정

| # | 구멍 | 심각도 | 깨지는 요구 | 닫는 위치 |
|---|---|---|---|---|
| H-1 | references에 doc_id 부재 + 의미(모집단) 미정의 → recall@k 불능 | 치명 | FR-11, FR-14, 목표 2 | AD-4 필드 확장 + recall 정의 신설 |
| H-2 | latency 측정 구간·tokens 합산 규칙 미정의 | 높음 | FR-13, FR-16, NFR-1 | AD-4 측정 계약 + shared 미들웨어 |
| H-3 | metadata 키·doc_id↔bigint 매핑 무소유 | 높음 | FR-5~7, FR-11 | AD-3·AD-9 연결 |
| H-4 | 검색 후처리(임계값·중복제거·컨텍스트 포맷)가 공정성 고정 목록 밖 | 높음 | NFR-1 (선언된 최대 실패 모드) | AD-6 확장, AD-1 경계 문장 |
| H-5 | iterations 의미(총 루프 vs 재검색) 충돌 | 중간 | FR-7, UX 재검색 배지 | AD-4 필드 사전 |
| H-6 | difficulty 값 집합·멀티홉 판별 기준 미정의 | 중간 | FR-14, NFR-2 | AD-9 강화 |
| H-7 | 🎲 예시 질문의 이중 소유 | 낮음 | UX 컴포넌트 규칙 | 결정 1줄 기록 |
| H-8 | 타임아웃 값의 UI/eval 분리 | 낮음 | FR-17, OQ-B | AD-6에 편입 |

**총평**: 스파인의 강점은 실물이다 — 봉투를 1곳에 두고(AD-4), 쓰기 소유자를 단일화하고(AD-3), 공정성 파라미터를 config 1곳에 몰았다(AD-6). 그래서 남은 구멍이 전부 **"그릇은 하나로 통일했는데 그릇에 담기는 값의 의미를 통일하지 않은"** 한 가지 패턴이라는 점이 특징적이다. H-1~H-3은 구현 착수 전(특히 인덱싱 스크립트와 eval 러너 작성 전)에 반드시 닫아야 한다 — 이 셋은 나중에 발견되면 재인덱싱 + 4개 앱 동시 수정 + 기존 평가 결과 폐기라는 최고 비용 경로로 되돌아온다. H-4는 코드 리뷰로도 막을 수 있지만, "최대 실패 모드"라고 스스로 선언한 항목이므로 규칙으로 명문화하는 편이 싸다.
