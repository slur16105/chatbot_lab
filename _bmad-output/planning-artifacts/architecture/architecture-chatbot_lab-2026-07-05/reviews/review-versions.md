# 버전·기술 사실 검증 리뷰 (웹 팩트체크)

- **대상**: `ARCHITECTURE-SPINE.md` (architecture-chatbot_lab-2026-07-05)
- **검증일**: 2026-07-05
- **방법**: PyPI/npm 레지스트리 직접 조회 + 공식 문서·Ollama 라이브러리 페이지 확인 + 웹 검색 교차 확인

## 종합 판정

**PASS (경미한 권고 3건)** — Stack 표의 모든 버전 라인과 명명된 기술이 실재하며, 검증 시점의 최신 릴리스 라인과 일치한다. 훈련 데이터에서 튀어나온 유령 버전이나 존재하지 않는 API 주장은 발견되지 않았다.

## 항목별 검증 결과

| 스파인 주장 | 실측값 (2026-07-05 기준) | 판정 |
| --- | --- | --- |
| FastAPI 0.139.x | PyPI 최신 **0.139.0** | ✅ 일치 |
| LangChain 1.3.x | PyPI 최신 **1.3.11** | ✅ 일치 |
| langchain-ollama 1.1.x | PyPI 최신 **1.1.0** (2026-04-07 릴리스) | ✅ 일치 |
| LangGraph 1.2.x | PyPI 최신 **1.2.7** | ✅ 일치 |
| Next.js 16.x (App Router) | npm 최신 **16.2.10** (Node 20.9+ 필요) | ✅ 일치 |
| `langgraph.prebuilt` 금지 사유 ("deprecated — `langchain.agents`로 이동") | LangGraph v1.0에서 deprecated, v2.0에서 제거 예정. `create_react_agent` → `from langchain.agents import create_agent` 마이그레이션 경로가 공식 문서·changelog로 확인됨 | ✅ 정확 |
| Ollama `llama3.1:8b` | Ollama 라이브러리에 존재, 4.9GB / 128K 컨텍스트, 여전히 제공 중 | ✅ 존재 |
| bge-m3 (1024차원, cosine) | Ollama 라이브러리에 존재(다운로드 5M+). BAAI 공식 스펙상 dense 벡터 차원 **1024 고정**, 최대 8192 토큰 | ✅ 정확 |
| Supabase pgvector + `documents` 테이블 + `match_documents` RPC | Supabase 공식 LangChain 가이드의 표준 패턴 그대로. pgvector 확장 현행 지원 확인. `vector(1024)`는 차원 제한 내 | ✅ 유효 |
| uv workspace | 공식 문서 확인 — 루트 `pyproject.toml`의 `[tool.uv.workspace] members = [...]` 방식, 각 멤버 폴더에 자체 `pyproject.toml` 필요 | ✅ 존재·정확 |

## 발견 사항 (권고)

### F-1 [LOW] llama3.1:8b는 2024년 모델 — 의도 확인 권장
Ollama 페이지 기준 "1년 전 업데이트"된 모델이다. 존재하고 학습 프로젝트 목적(전 단계 동일 모델 고정)에는 문제없으나, "현재도 최선의 8B급 선택인지"는 스파인에 근거가 없다. CLAUDE.md도 "모델 TBD, 제안"이라 표기하므로, 스파인이 이를 확정처럼 굳히기 전에 최신 8B급 대안(예: 최신 Llama/Qwen 계열) 비교를 한 줄이라도 남기면 좋다. 어차피 AD-6 구조상 config 1곳 교체로 바꿀 수 있어 리스크는 낮다.

### F-2 [LOW] 패치 버전 핀은 구현 시점에 재확인 필요
Stack 표는 `.x` 라인 고정이라 지금은 전부 유효하지만, 실제 `pyproject.toml`에 핀을 박는 시점(구현 착수 시)에 PyPI 재조회가 필요하다. 특히 FastAPI는 0.x대라 마이너 범프에도 breaking change가 올 수 있다 — `0.139.*` 수준으로 핀하는 것을 권장.

### F-3 [INFO] SupabaseVectorStore Python 버전의 LangChain 1.x 호환성은 미검증
스파인은 어차피 "자체 테이블 생성 금지, 커스텀 리트리버로 `match_documents` 호출"을 규칙으로 삼았으므로 실질 영향은 없다. 다만 참고로, Python `SupabaseVectorStore`는 `langchain-community` 소속이며 LangChain 1.x 라인과의 호환 상태를 이번 검증에서 직접 확인하지 않았다. 커스텀 리트리버 규칙(AD-3)을 유지하는 한 문제되지 않는다.

## 미검증으로 남긴 것

- Python 3.12+ : 명백히 현행 (별도 검증 생략)
- HotpotQA 데이터셋 접근성 : 스파인 범위 밖 (데이터 준비 스토리에서 확인 권장)

## 출처

- PyPI: fastapi / langchain / langchain-ollama / langgraph (JSON API 직접 조회)
- npm registry: next@latest
- [LangGraph v1 migration guide](https://docs.langchain.com/oss/python/migrate/langgraph-v1), [LangGraph 1.0 GA changelog](https://changelog.langchain.com/announcements/langgraph-1-0-is-now-generally-available), [langgraph#6404](https://github.com/langchain-ai/langgraph/issues/6404)
- [Ollama llama3.1](https://ollama.com/library/llama3.1), [Ollama bge-m3](https://ollama.com/library/bge-m3)
- [BAAI/bge-m3 (HuggingFace)](https://huggingface.co/BAAI/bge-m3), [Zilliz bge-m3 가이드](https://zilliz.com/ai-models/bge-m3)
- [Supabase LangChain 가이드](https://supabase.com/docs/guides/ai/langchain), [Supabase pgvector](https://supabase.com/docs/guides/database/extensions/pgvector)
- [uv workspaces 공식 문서](https://docs.astral.sh/uv/concepts/projects/workspaces/)
