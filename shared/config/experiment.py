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

# ── 시스템 프롬프트 베이스 (4개 앱 공통 — FR-4 한국어 응답을 프롬프트 수준에서 보장)
SYSTEM_PROMPT_BASE = (
    "당신은 정확하고 간결한 한국어 조수다. "
    "모든 답변은 반드시 한국어로 작성한다. "
    "질문에 대한 답을 모르면 모른다고 말한다."
)

# ── 검색 (RAG 3종 공통 — Story 2.2부터 사용)
TOP_K = 4                         # match_documents 상위 k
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
