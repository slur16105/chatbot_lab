"""컨텍스트 조립 — 검색 문단을 LLM 프롬프트로 만드는 단일 포맷 (AD-6).

RAG 챗봇 3종이 이 함수만 사용한다. 앱 로컬 프롬프트 조립 금지 —
포맷이 달라지면 단계 비교가 프롬프트 차이에 오염된다(NFR-1).
"""

from shared.prompts import RAG_USER_PROMPT
from shared.schema.envelope import Reference


def build_context(references: list[Reference]) -> str:
    """검색 문단들을 '제목: 내용' 블록으로 이어붙인다."""
    return "\n\n".join(f"### {r.title}\n{r.content}" for r in references)


def build_rag_prompt(question: str, references: list[Reference]) -> str:
    """질문 + 검색 문단 → LLM에 넘길 최종 사용자 프롬프트."""
    return RAG_USER_PROMPT.format(context=build_context(references), question=question)
