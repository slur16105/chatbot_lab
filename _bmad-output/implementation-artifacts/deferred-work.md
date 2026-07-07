# Deferred Work

## Deferred from: code review of 1-1-project-foundation-setup (2026-07-06)

- ROOT_DIR(.env 탐색)가 editable 설치 전제 — 배포 도입(2차 범위) 시 재검토
- 테스트/린트 도구 미도입 — 스파인 미결 항목, 필요 시 에픽 진행 중 결정

## 사용자 희망 보너스 과제 (1차 실험 완료 후)

- **직접 청킹 실습**: 사용자가 고른 임의 문서(PDF/블로그 등)를 여러 청킹 전략(고정 길이/문단/오버랩)으로 잘라 기존 documents 창고에 추가하고 검색 품질 비교 — 기존 인덱싱 스크립트 재사용, 단 1차 평가 실험 완료 전에는 창고에 혼입 금지(NFR-1). 확장 아이디어: metadata 꼬리표(출처/청킹전략) + match_documents filter로 문서 선택 검색, UI에 문서 선택 드롭다운 추가 — 같은 문서의 청킹 전략별 비교 실험 가능

## Deferred from: code review of 1-3 (2026-07-06)

- 질문 문체 혼재("~인가?"/"~인가요?") — 기능 영향 없음, 시연 품질 이슈. Epic 4 진행 중 여유 시 통일
- **Story 3.3 채점 전달 노트**: 채점 gold는 한국어 정답 기준. 영어 원본과 문자열이 다른 66건은 정상 번역이며, 일부 정답은 의미 보존 축약 존재(계급·수식어 소실 소수 건) — 채점 루브릭에 "의미 동일성" 기준 명시 필요

## Deferred from: code review of 1-4 (2026-07-06)

- extension_in_public advisor — vector 확장이 public 스키마에 설치됨(Supabase security WARN). 권장은 별도 스키마(예: extensions) 이동이나, vector 타입·연산자(<=>) 한정이 스키마 전반에 파급되어 학습 단계 가독성을 해침. 단일 신뢰 앱·서비스키 접근 환경에선 위험 낮아 보류. 프로덕션 지향 시 `create extension vector with schema extensions;`로 재설치 검토.
- 최종 건수 검증 게이트가 "테이블 총행 == 소스 문서 수"를 요구 — 소스가 줄거나 외부에서 행이 유입되면 오탐(특히 증분은 고아행을 지우지 않음). 현재 고정 1,996건 단일 데이터셋에선 무해. 데이터셋 갱신 파이프라인 도입 시 "todo doc_id 전부 존재" 기준으로 교체 검토.

## Deferred from: code review of 2-1 (2026-07-06)

- 응답 잘림 미감지 — MAX_TOKENS(num_predict) 도달 시 done_reason="length"인데 봉투·로그에 흔적 없음. RAG 단계(2.2+)에서 컨텍스트가 길어지면 잘림 빈도 상승 — shared/llm.py에서 done_reason 전달·로깅 검토.
- 동시 요청 시 latency_ms에 Ollama 생성 큐 대기 포함 — 단일 사용자 로컬에선 무해. **Story 3.1 eval 러너는 봇별 순차 호출로 설계**해 이 왜곡을 회피할 것(4봇 병렬은 가능, 같은 봇에 동시 2요청 금지).
- 초장문 question의 num_ctx 침묵 잘림 — 통제된 200문항 평가에선 위험 낮음. UI 노출 시 max_length 가드 검토.

## Deferred from: code review of 2-2 (2026-07-06)

- 프롬프트 위치 통일 — RAG_USER_PROMPT(shared/context.py)·SYSTEM_PROMPT_BASE(shared/config/experiment.py)가 스파인 AD-6 규정("/shared/prompts/에 단일 정의")과 위치가 다름. LangChain 분해 프롬프트가 추가되는 **Story 2.3에서 /shared/prompts/로 일괄 이동** 권장 — 분산 3곳(experiment·context·prompts) 방지.
- 검색 문서 내용의 프롬프트 구조 위장(injection) 펜싱 — 고정 코퍼스라 현재 위험 낮음. 모델 출력이 재검색 질의로 되돌아가는 4단계(LangGraph) 착수 전 컨텍스트 구분자 강화 검토.

## Deferred from: code review of 2-3 (2026-07-06)

- ChatOllama(3단계)와 ollama.Client(1·2단계)의 내부 기본값 차이(keep_alive, 스트리밍 집계 등) — 타임아웃·모델 파라미터는 정렬했으나 클라이언트 계층이 다름. Epic 3 평가에서 단계 간 지표(특히 latency)에 설명 불가한 차이가 보이면 이 지점 재점검.

## Deferred from: code review of 2-4 (2026-07-06)

- 판단 프롬프트의 컨텍스트 누적 성장 — 최대 16문서(4라운드×TOP_K 4), 장문 문서 편중 시 NUM_CTX 8192 초과 가능(문서 최대 4,193자 실측). 판단 로그에 문서 수·문자 수를 남기게 함 — Epic 3 평가 중 절단 의심 시 NUM_CTX 상향 또는 판단 컨텍스트 상한 도입.
- langgraph 스모크의 iterations≥1 게이트가 LLM 판단에 의존(플레이키 가능) — temp 0 + gold 누락 실측 브리지 케이스로 위험 낮음. Ollama/모델 버전 교체 시 재평가.

## Deferred from: code review of 2-5 (2026-07-06)

- run_all --smoke의 wall-clock 예산 부재 — 요청당 read 타임아웃 1,440초 × 순차 7요청이 이론상 수 시간까지 허용. 로컬 1인 실험실에선 수용(실측 ~2분). CI/자동화 도입 시 전체 예산 상한 추가.


## Deferred from: Story 3.6 (2026-07-07)

- 하이브리드 검색 튜닝 — 무가중 RRF는 열세로 판정(§12). 가중 RRF(의미 축 우선), 흔한 토큰 필터(IDF 컷), 리랭커 결합 시 재평가 가치 있음. 인프라(fts·hybrid_match_documents·SEARCH_MODE)는 보존됨.

## 차기 확장 아이디어 (2026-07-07, 사용자 제안)

- **대화형 RAG(멀티턴)** — 현 UI는 설계상 1문1답·기록 없음(PRD 2차 범위). 확장 시 필요 부품: 후속 질문 재작성(지시어 해소), 대화 이력 전달(무상태 유지 시 클라이언트 보관), 이력 요약, UI 말풍선 누적. "대화형 RAG"는 실무 챗봇 필수 주제 — Epic 5 후보.
- 🎲 예시 질문을 평가 데이터 기반 "시연 검증 세트"로 교체함(LangGraph 정답·Plain 오답 10문항) — 재평가 후 재선별 시 같은 스크립트 로직 재사용 가능.
