"""실험 공정성 설정 단일 정의 (아키텍처 AD-6 — NFR-1 "문서화된 고정 조건").

4개 챗봇이 이 값들을 그대로 임포트한다. 앱 로컬 오버라이드 금지.
여기 있는 값이 곧 실험 조건 문서다 — 바꾸면 4개 챗봇이 동시에 바뀐다(공정성 유지).

비밀 정보(.env)는 여기 두지 않는다 — shared/config/settings.py (AD-7).
"""

# ── LLM (전 단계 동일 — FR-8)
LLM_MODEL = "llama3.1:8b"
EMBED_MODEL = "bge-m3"           # 1024차원, cosine (AD-3)
TEMPERATURE = 0.0                 # 재현성 우선 — 같은 질문에 최대한 같은 답
MAX_TOKENS = 1024                 # 응답 상한 (ollama options.num_predict)
NUM_CTX = 8192                    # 컨텍스트 창 명시 — 서버 기본값 의존 금지 (최악 실측 5,100토큰 + 여유)

# ── 프롬프트는 여기 없음 — 전부 shared/prompts/ (AD-6, Story 2.3에서 이동)

# ── 검색 (RAG 3종 공통 — Story 2.2부터 사용)
TOP_K = 4                         # match_documents 상위 k
SEARCH_MODE = "semantic"          # "semantic" | "hybrid" — 3.6 실험 결과 semantic 유지(하이브리드는 무가중 RRF에서 열세)
MAX_SUB_QUESTIONS = 4             # LangChain 분해 상한 — 검색 라운드 수 좌우 (FR-6)
MAX_ITERATIONS = 3                # LangGraph 재검색 상한 (FR-7)

# ── 운영 (UI·eval 공용 단일값)
TIMEOUT_S = 120                   # LangGraph 3회 반복 × 로컬 8B 감안 [ASSUMPTION — 실측 후 확정]

# ── 포트 고정 (AD-5)
PORT_PLAIN = 8001
PORT_BASIC_RAG = 8002
PORT_LANGCHAIN_RAG = 8003
PORT_LANGGRAPH_RAG = 8004
PORT_UI = 3000
# localhost와 127.0.0.1은 브라우저 origin 비교상 다른 문자열 — 둘 다 허용 (리뷰 반영)
CORS_ORIGINS = [f"http://localhost:{PORT_UI}", f"http://127.0.0.1:{PORT_UI}"]
