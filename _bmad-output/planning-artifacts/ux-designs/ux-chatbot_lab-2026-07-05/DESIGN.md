---
title: "chatbot_lab 비교 UI — DESIGN.md"
status: final
created: 2026-07-05
updated: 2026-07-05
sources:
  - ../../prds/prd-chatbot_lab-2026-07-05/prd.md
name: chatbot_lab
description: RAG 4단계 비교 실험실 — "4명의 챗봇 친구에게 같은 질문을 던진다"는 친근한 채팅앱 감성의 데스크톱 웹 UI. (friendly-chat 디렉션 기준)
colors:
  # 캔버스 / 표면
  surface-canvas: '#fdf8f3'      # 크림 배경 — 앱 전체 캔버스
  surface-panel: '#ffffff'       # 답변 패널(봇 카드) 배경
  surface-bubble: '#f4f0ea'      # 봇 말풍선 기본 배경
  surface-chip: '#f7f0e7'        # 지표 칩·보조 표면
  # 포인트 컬러
  coral: '#ff7a59'               # 메인 — 로고, 전송 버튼, 강조
  coral-soft: '#ffe9e2'          # 코랄 연함 — Basic RAG 아바타·참조 pill 배경
  coral-deep: '#d05537'          # 코랄 pill 텍스트 (대비 확보용)
  teal: '#2bb3a3'                # 보조 — LangGraph 재검색 배지
  teal-soft: '#dff5f2'           # 틸 연함 — LangGraph 아바타·정답 말풍선·pill 배경
  teal-deep: '#1d8a7c'           # 틸 pill 텍스트
  lavender: '#8b7ff5'            # LangChain 계열
  lavender-soft: '#eceafd'       # 라벤더 연함 — LangChain 아바타·하위질문 말풍선
  lavender-deep: '#6a60d8'       # 라벤더 pill 텍스트
  yellow: '#ffc94d'              # Plain 계열
  yellow-soft: '#fff3d6'         # 옐로 연함 — Plain 아바타·힌트 말풍선
  yellow-deep: '#8a7a4d'         # 힌트 말풍선 텍스트
  # 텍스트
  text-primary: '#3d3a36'        # 본문
  text-secondary: '#9b948c'      # 보조 텍스트·별명·placeholder
  text-tertiary: '#c9c1b6'       # 가장 흐린 보조 (타이핑 점 등)
  # 상태 ([ASSUMPTION] 에러 색 — 디렉션 HTML에 없어 코랄 계열에서 파생)
  error: '#d05537'
  error-soft: '#ffe9e2'
typography:
  # 시스템 폰트 스택 — 웹폰트 로딩 없음
  base:
    fontFamily: '-apple-system, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif'
  title:
    fontSize: 21px
    fontWeight: '800'
    letterSpacing: -0.3px
  bot-name:
    fontSize: 14px
    fontWeight: '700'
  bot-tag:
    fontSize: 10.5px
  bubble:
    fontSize: 13px
    lineHeight: '1.75'
  input:
    fontSize: 15px
  caption:
    fontSize: 11px
  metric:
    fontSize: 11px
rounded:
  sm: 14px          # 로고 박스 급
  md: 18px          # 말풍선 큰 모서리
  lg: 20px          # 답변 패널 카드
  xl: 22px          # 최상위 프레임
  bubble-tip: 4px   # 말풍선 왼쪽 위 "꼬리" 모서리
  full: 9999px      # pill·배지·입력 바·버튼·아바타
spacing:
  '1': 4px
  '2': 8px
  '3': 12px
  '4': 16px
  '5': 22px
  '6': 28px
  panel-gap: 16px       # 4패널 그리드 간격
  bubble-pad: '12px 14px'
  page-x: 28px
components:
  answer-panel:
    background: '{colors.surface-panel}'
    radius: '{rounded.lg}'
    shadow: '0 6px 18px rgba(120,90,60,.09)'
    avatar-size: 38px
    avatar-radius: '{rounded.full}'
  chat-bubble:
    background: '{colors.surface-bubble}'
    radius: '{rounded.bubble-tip} {rounded.md} {rounded.md} {rounded.md}'
    padding: '{spacing.bubble-pad}'
    fontSize: '{typography.bubble.fontSize}'
    lineHeight: '{typography.bubble.lineHeight}'
  metrics-footer:
    chip-background: '{colors.surface-chip}'
    chip-radius: '{rounded.full}'
    chip-padding: '5px 10px'
    fontSize: '{typography.metric.fontSize}'
    color: '#6d675f'
  badge-loop:
    background: '{colors.teal}'
    color: '#ffffff'
    radius: '{rounded.full}'
    padding: '5px 12px'
    fontSize: 11px
    fontWeight: '700'
  reference-docs:
    pill-radius: '{rounded.full}'
    pill-padding: '4px 11px'
    fontSize: 11px
    # 패널 계열별 pill 색: basic → coral-soft/coral-deep, chain → lavender-soft/lavender-deep, graph → teal-soft/teal-deep
  ask-bar:
    background: '{colors.surface-panel}'
    radius: '{rounded.full}'
    shadow: '0 8px 24px rgba(120,90,60,.14)'
    input-fontSize: '{typography.input.fontSize}'
  button-send:
    background: '{colors.coral}'
    color: '#ffffff'
    height: 46px
    radius: '{rounded.full}'
    fontWeight: '700'
  button-random:
    # [ASSUMPTION] 🎲 버튼 — 디렉션 HTML 미포함. 전송 버튼과 형제이되 보조 위계(칩 톤)로 파생
    background: '{colors.surface-chip}'
    color: '{colors.text-primary}'
    height: 46px
    radius: '{rounded.full}'
  loading-typing:
    background: '{colors.surface-bubble}'
    dot-color: '{colors.text-tertiary}'
    dot-size: 9px
    caption-color: '{colors.text-secondary}'
  error-state:
    # [ASSUMPTION] 에러 상태 — 디렉션 HTML 미포함. 힌트 말풍선 패턴 + error 색 파생
    background: '{colors.error-soft}'
    color: '{colors.error}'
    radius: '{rounded.bubble-tip} {rounded.md} {rounded.md} {rounded.md}'
    retry-style: '텍스트 버튼, {colors.coral}, 밑줄'
---

## Brand & Style

chatbot_lab의 비교 UI는 실험 도구이지만, 표정은 실험실이 아니라 **채팅앱**이다. "4명의 챗봇 친구에게 같은 질문을 던진다"는 은유가 전부를 지배한다 — 각 파이프라인(Plain / Basic RAG / LangChain RAG / LangGraph RAG)은 아바타와 별명을 가진 캐릭터이고, 답변은 말풍선으로 도착한다. 크림 캔버스, 큰 라운드, 코랄·틸 포인트가 데이터 비교의 딱딱함을 걷어내 비개발자도 결과 차이를 부담 없이 체감하게 한다.

단, PRD의 반대 지표("UI 꾸미기에 시간을 쏟느라 구현·평가가 미완성되는 것")가 상한선이다. 이 문서의 토큰은 확정된 friendly-chat 디렉션 HTML에서 그대로 추출한 것이며, 여기에 없는 장식은 만들지 않는다. 한국어 데스크톱 전용 웹이고, UI 시스템 없이 커스텀 CSS로 구현한다.

## Colors

- **크림 캔버스 `{colors.surface-canvas}` (#fdf8f3)** — 앱 전체 배경. 흰 패널이 "종이 위 카드"처럼 떠 보이게 하는 따뜻한 바탕. 순수 회색은 어디에도 쓰지 않는다.
- **패널 화이트 `{colors.surface-panel}` (#ffffff)** — 답변 패널과 입력 바. 크림 위에서 콘텐츠 영역임을 알리는 유일한 순백.
- **봇 말풍선 `{colors.surface-bubble}` (#f4f0ea)** — 기본 답변 말풍선. 채팅앱의 회색 말풍선 역할을 하는 따뜻한 모래색.
- **코랄 `{colors.coral}` (#ff7a59)** — 브랜드 메인. 로고 박스, 전송 버튼, 강조 텍스트에만 쓴다. 특정 패널의 소유가 아니다(단, 연한 코랄 `{colors.coral-soft}`는 Basic RAG 계열색).
- **틸 `{colors.teal}` (#2bb3a3)** — "확신"의 색. LangGraph 재검색 배지(흰 글자)와 정답 말풍선 `{colors.teal-soft}`에 쓴다. 시연의 클라이맥스가 이 색으로 도착한다.
- **패널 계열색 4종** — Plain=옐로(`{colors.yellow-soft}`), Basic=코랄(`{colors.coral-soft}`), LangChain=라벤더(`{colors.lavender-soft}`), LangGraph=틸(`{colors.teal-soft}`). 아바타 배경과 참조 문서 pill에 일관 적용해 "누구의 답인지"를 색만으로 구분한다. pill 텍스트는 각 계열의 `-deep` 톤으로 대비를 확보한다.
- **텍스트** — 본문 `{colors.text-primary}` (#3d3a36, 순흑 아님), 보조 `{colors.text-secondary}` (#9b948c), 최약 `{colors.text-tertiary}` (#c9c1b6).
- **에러 `{colors.error}` / `{colors.error-soft}`** — [ASSUMPTION] 디렉션 HTML에 에러 상태가 없어, 별도의 빨강을 도입하지 않고 코랄 딥 톤(#d05537)을 재사용했다. "실패"도 이 팔레트의 온기 안에서 표현한다.

금지: 순수 검정/순수 회색, 채도 높은 빨강, 그라디언트, 패널 계열색을 계열 밖 용도로 쓰는 것.

## Typography

시스템 폰트 스택(`{typography.base.fontFamily}`) 하나로 끝낸다. 웹폰트를 로딩하지 않는다 — 로컬 실험 도구는 즉시 떠야 한다.

- **타이틀** `{typography.title}` — 21px/800, 자간 -0.3px. 헤더의 "chatbot_lab — RAG 비교 실험실" 한 곳뿐.
- **봇 이름** `{typography.bot-name}` (14px/700) + **별명** `{typography.bot-tag}` (10.5px, 보조색) — 패널 헤드의 2줄 구성. 별명("기억력만 믿는 친구" 등)이 캐릭터를 만든다.
- **말풍선 본문** `{typography.bubble}` — 13px, 행간 1.75. 한국어 장문이 읽히는 기준 행간이므로 줄이지 않는다.
- **입력** `{typography.input}` (15px) — 화면에서 가장 큰 본문. 질문이 주인공이다.
- **캡션/지표** 11px — pill, 칩, 배지, 참조 문서 라벨 공통.

굵기는 400(본문) / 600~700(라벨·이름) / 800(타이틀) 3단만 쓴다.

## Layout & Spacing

고정 데스크톱 레이아웃. 콘텐츠 폭 1360px 중앙 정렬, 좌우 패딩 `{spacing.page-x}` (28px). 모바일 대응 없음(확정 결정).

구조는 세로 3단 — 헤더 → 4열 답변 그리드(`repeat(4, 1fr)`, 간격 `{spacing.panel-gap}` 16px) → 하단 공용 입력 바. 그리드가 남는 높이를 모두 가져가고(flex:1), 입력 바는 항상 하단에 머문다.

간격 스케일은 4 / 8 / 12 / 16 / 22 / 28. 말풍선 내부 `{spacing.bubble-pad}` (12px 14px), 말풍선 사이 10px, 패널 헤드 패딩 14px 16px.

## Elevation & Depth

그림자는 전부 **따뜻한 갈색 계열** `rgba(120,90,60, …)` — 차가운 검정 그림자를 쓰지 않는다. 3단계만 존재한다.

- 답변 패널: `0 6px 18px rgba(120,90,60,.09)` — 카드가 크림 위에 살짝 뜬 정도.
- 입력 바: `0 8px 24px rgba(120,90,60,.14)` — 화면에서 가장 뜬 요소. 입력이 주인공임을 그림자로도 말한다.
- 최상위 프레임(있을 경우): `0 20px 50px rgba(120,90,60,.18)`.

말풍선·pill·칩은 그림자 없음 — 색 톤 차이로만 구분한다.

## Shapes

"말랑함"이 형태 언어다.

- **완전 라운드 `{rounded.full}`** — 입력 바, 전송/🎲 버튼, 아바타, 참조 문서 pill, 지표 칩, 재검색 배지. 상호작용 가능하거나 알약 크기인 것은 전부 pill이다.
- **말풍선** `{rounded.bubble-tip}` `{rounded.md}` `{rounded.md}` `{rounded.md}` (4px 18px 18px 18px) — 왼쪽 위 모서리만 4px로 죄어 "봇이 말하는" 꼬리 방향을 만든다. 4패널 모두 동일 방향(봇은 항상 왼쪽에서 말한다).
- **패널 카드** `{rounded.lg}` (20px), 로고 박스 `{rounded.sm}` (14px).

직각 모서리는 이 화면에 존재하지 않는다.

## Components

- **answer-panel (봇 카드)** — 흰 배경 `{rounded.lg}` 카드. 구조: 헤드(아바타 38px 원형 + 이름/별명 2줄) → 본문(말풍선들, flex:1) → 지표 푸터. 아바타 배경은 패널 계열색(soft). 아바타 이모지: 💬 Plain / 📚 Basic RAG / 🔗 LangChain RAG / 🧭 LangGraph RAG(이름 옆 ⭐).
- **chat-bubble (말풍선)** — 기본 `{colors.surface-bubble}`. 변형: `hint`(옐로 소프트·11.5px — Plain의 "문서를 찾아보지 않고 대답했어요" 자기 고백), `sub`(라벤더 소프트 — LangChain 하위 질문 표시), `best`(틸 소프트 — LangGraph 정답).
- **metrics-footer (지표 푸터)** — 칩 나열: `⏱ 응답시간` · `🎫 토큰` · `📄 참조 문서 건수`(RAG 패널만). 칩은 `{colors.surface-chip}` 배경 pill, 11px. 로딩 중엔 `⏱ 생각 중` `🎫 —` 처럼 자리를 유지한다.
- **badge-loop (재검색 배지)** — LangGraph 전용. `{colors.teal}` 배경 + 흰 글자 pill, "🔄 재검색 N회". 답변 말풍선 **위**에 배치 — 답이 보이기 전에 과정이 먼저 보인다.
- **reference-docs (참조 문서)** — "📄 참조 문서 N건" 라벨(11px, 보조색) + 문서 제목 pill들. pill 색은 패널 계열(soft 배경 + deep 텍스트). 접기/펼치기 가능 — 접힌 상태는 라벨만, 펼치면 pill 목록. [ASSUMPTION] 접힘 표시로 라벨 앞 ▸/▾ 사용 — 디렉션 HTML은 펼침 상태만 보여줌.
- **ask-bar (공용 입력 바)** — 하단 전폭 pill. 좌측 ✨ 이모지 + 자유 입력 필드(placeholder는 `{colors.text-secondary}`) + **🎲 랜덤 질문 버튼**(`{components.button-random}` — 입력창을 채우기만 함) + **전송 버튼**("전송 ➤", 코랄 pill, 높이 46px).
- **loading (타이핑 점)** — 말풍선 안에 9px 원 3개(`{colors.text-tertiary}` 톤 교차, 순차 애니메이션), 아래 "답변 생성 중…" 12.5px + 봇별 한 줄 설명 11px. 패널 중앙 배치.
- **error (응답 실패)** — [ASSUMPTION] `{colors.error-soft}` 말풍선에 "😵 응답 실패" + `다시 시도` 텍스트 버튼(코랄, 밑줄). 해당 패널 안에서만 표시하며 다른 패널을 침범하지 않는다.

## Do's and Don'ts

| Do | Don't |
|---|---|
| 패널 계열색(옐로/코랄/라벤더/틸)을 아바타·pill에 일관 적용 | 계열색을 다른 패널이나 공용 요소에 섞어 쓰기 |
| 그림자는 갈색 계열 3단계만 | 검정 그림자, 말풍선·pill에 그림자 |
| 상호작용 요소는 전부 pill (`{rounded.full}`) | 직각·약한 라운드 버튼 |
| 시스템 폰트, 즉시 렌더 | 웹폰트 로딩, 디스플레이 서체 추가 |
| 틸 배지·틸 말풍선은 LangGraph의 "확신"에만 | 틸을 범용 성공색으로 확장 |
| 에러도 팔레트 안(코랄 딥)에서 | 채도 높은 빨강 도입 |
| 지표는 칩 3종(⏱/🎫/📄)으로 고정 | 지표 추가·그래프 등 UI 확장 (PRD 반대 지표: UI 과투자 금지) |
