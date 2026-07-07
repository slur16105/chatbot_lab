"""커스텀 리트리버 — match_documents RPC로만 검색 (아키텍처 AD-3).

RAG 챗봇 3종(basic·langchain·langgraph)이 공용으로 쓰는 유일한 검색 경로.
- 프레임워크 벡터스토어(SupabaseVectorStore 등) 사용 금지 — 자체 테이블 생성 위험.
- 반환 식별자는 metadata.doc_id (bigint 내부 id 노출 금지).
- 읽기 전용 — 이 모듈에 쓰기 코드를 두지 않는다 (쓰기는 shared/indexing만).
- doc_id 기준 중복 제거·검색 순서 유지 (AD-4 references 의미론).

장애 구분(2.1 리뷰 학습): 임베딩·창고 실패, 이상 응답(차원 불일치·0건)은
RetrieverUnavailableError 로 승격 — 앱이 503으로 매핑한다.
"""

import re
from functools import lru_cache

import httpx
import ollama
from supabase import ClientOptions, create_client

from shared.config.experiment import EMBED_MODEL, SEARCH_MODE, TIMEOUT_S, TOP_K
from shared.config.settings import get_settings
from shared.llm import get_ollama_client
from shared.schema.envelope import Reference

EMBED_DIM = 1024  # bge-m3 (AD-3)


class RetrieverUnavailableError(Exception):
    """임베딩(Ollama) 또는 창고(Supabase)에 도달할 수 없거나 이상 응답 — 앱은 503으로 매핑."""


@lru_cache
def _supabase_client():
    s = get_settings()
    # 타임아웃 명시 — 라이브러리 기본값 의존 금지 (AD-6 단일값, 2.2 리뷰 반영)
    return create_client(s.supabase_url, s.supabase_key, options=ClientOptions(postgrest_client_timeout=TIMEOUT_S))


def embed_question(question: str) -> list[float]:
    """질문 1건을 bge-m3 벡터(1024차원)로 변환. 이상 응답은 명확한 예외로."""
    try:
        embs = get_ollama_client().embed(model=EMBED_MODEL, input=[question]).get("embeddings") or []
    except (httpx.HTTPError, ConnectionError) as e:
        raise RetrieverUnavailableError(f"임베딩 실패 — Ollama({get_settings().ollama_host}): {e}") from e
    except ollama.ResponseError as e:
        raise RetrieverUnavailableError(f"임베딩 실패 — 모델 '{EMBED_MODEL}' 미설치?: {e}") from e

    if not embs or len(embs[0]) != EMBED_DIM:
        got = len(embs[0]) if embs else "없음"
        raise RetrieverUnavailableError(f"임베딩 이상 응답 — 차원 {got} (기대 {EMBED_DIM}): 모델 설정 확인")
    return embs[0]


_LATIN = re.compile(r"[A-Za-z][A-Za-z0-9.&'-]*")


def _keyword_query(question: str) -> str:
    """질문에서 라틴 토큰(고유명사)만 추출해 OR tsquery 문자열로.

    한국어 조사 문제('Guedes가'≠'Guedes')를 우회하는 정직한 단순 구성(형태소 분석기 미도입).
    라틴 토큰이 없으면 빈 문자열 → SQL 쪽에서 키워드 축 자동 생략(의미 검색만).
    """
    tokens = [t.strip(".&'-") for t in _LATIN.findall(question)]
    tokens = [t for t in dict.fromkeys(tokens) if len(t) >= 2]  # 중복 제거·1글자 제외
    return " | ".join(tokens)


def retrieve(question: str, k: int = TOP_K) -> list[Reference]:
    """질문과 가까운 문단 상위 k개. SEARCH_MODE에 따라 의미 단독 또는 하이브리드(RRF).

    k 기본값(TOP_K)은 실험 조건(AD-6) — 재검색 로직(4단계) 외에는 바꾸지 말 것.
    """
    emb = embed_question(question)
    try:
        if SEARCH_MODE == "hybrid":
            rows = (
                _supabase_client()
                .rpc("hybrid_match_documents",
                     {"query_embedding": emb, "query_text": _keyword_query(question), "match_count": k})
                .execute()
                .data
            ) or []
        else:
            rows = (
                _supabase_client()
                .rpc("match_documents", {"query_embedding": emb, "match_count": k})
                .execute()
                .data
            ) or []  # data가 None으로 오는 경우 방어 (리뷰 반영)
    except Exception as e:  # supabase-py는 자체 예외 계층이 얕음 — 검색 실패는 모두 창고 장애로 승격
        raise RetrieverUnavailableError(f"창고 검색 실패 — Supabase: {e}") from e

    refs: list[Reference] = []
    seen: set[str] = set()
    for row in rows:
        meta = row.get("metadata") or {}
        doc_id = meta.get("doc_id")
        if not doc_id or doc_id in seen:  # doc_id 없는 행 방어 + 중복 제거(순서 유지)
            continue
        seen.add(doc_id)
        # "키는 있고 값이 null"도 방어 — .get 기본값만으로는 부족 (2.1 교훈과 동일)
        refs.append(
            Reference(doc_id=doc_id, title=meta.get("title") or doc_id, content=row.get("content") or "")
        )

    if not refs:
        # 빈 [문서] 블록으로 LLM을 부르면 무근거 답변이 RAG로 위장한다 (리뷰 반영)
        raise RetrieverUnavailableError("검색 결과 0건 — 창고가 비었거나 인덱싱 상태를 확인하세요")
    return refs
