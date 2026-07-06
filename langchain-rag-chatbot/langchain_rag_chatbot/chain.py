"""3단계 LangChain 체인 — 분해 → 하위 질문별 검색 → 합집합 근거로 답변 (FR-6).

LangChain이 처음 등장하는 지점. 단, 새로 담당하는 것은 오케스트레이션뿐이다:
- 검색: shared.db.retriever.retrieve (AD-3 — 로컬 재구현 금지)
- 프롬프트: shared.prompts (AD-6 단일 정의)
- LLM 파라미터: shared.config.experiment 값만 (AD-6)
"""

import re
from dataclasses import dataclass

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from shared.config.experiment import MAX_SUB_QUESTIONS, TOP_K
from shared.context import build_rag_prompt
from shared.db.retriever import retrieve
from shared.llm import extract_usage, get_chat_ollama
from shared.prompts import DECOMPOSE_PROMPT, SYSTEM_PROMPT_BASE
from shared.schema.envelope import Reference

# 번호 매김("1. " / "2) ")만 제거 — 구분자 없는 숫자 시작 문장("1999년에…")은 건드리지 않는다 (리뷰 High 반영)
_NUMBERING = re.compile(r"^\d{1,2}[.)]\s*")


@dataclass
class ChainResult:
    answer: str
    sub_questions: list[str]
    references: list[Reference]
    tokens_prompt: int
    tokens_completion: int


def _parse_sub_questions(text: str, original: str) -> list[str]:
    """분해 출력을 줄 단위로 파싱. 0개면 원 질문으로 폴백(500 방지).

    방어(리뷰 반영): 번호는 구분자 필수 정규식으로만 제거(숫자 시작 문장 보존),
    헤더성 메타 줄(':'로 끝남)·2글자 이하 줄 제외, 중복 제거(순서 유지).
    """
    lines: list[str] = []
    for raw in text.splitlines():
        line = _NUMBERING.sub("", raw.strip().lstrip("-*•").strip()).strip()
        if len(line) <= 2 or line.endswith(":"):  # 1~2글자 조각·"하위 질문:" 류 헤더 제외
            continue
        lines.append(line)
    lines = list(dict.fromkeys(lines))  # 중복 제거 (순서 유지) — 동일 질문 재검색 낭비 방지
    if len(lines) > MAX_SUB_QUESTIONS:
        print(f"[분해] 과분해 {len(lines)}개 → 상한 {MAX_SUB_QUESTIONS}개로 절단", flush=True)  # AR-12
    return lines[:MAX_SUB_QUESTIONS] or [original]


def run_chain(question: str) -> ChainResult:
    llm = get_chat_ollama()  # 공용 팩토리 — 4단계와 동일 설정 (AD-1)
    tokens_p = tokens_c = 0

    # 1) 분해 — LCEL 파이프 (프롬프트 | LLM), 파서는 토큰 집계를 위해 메시지 단계에서 멈춤
    decompose = ChatPromptTemplate.from_messages(
        [("system", SYSTEM_PROMPT_BASE), ("user", DECOMPOSE_PROMPT)]
    ) | llm
    msg = decompose.invoke({"question": question})
    p, c = extract_usage(msg)
    tokens_p, tokens_c = tokens_p + p, tokens_c + c
    sub_questions = _parse_sub_questions(StrOutputParser().invoke(msg), question)
    print(f"[분해] {question} → {sub_questions}", flush=True)  # AR-12: stdout 로그

    # 2) 하위 질문별 검색 → doc_id 합집합 (순서 유지, AD-4)
    references: list[Reference] = []
    seen: set[str] = set()
    for sq in sub_questions:
        for ref in retrieve(sq, k=TOP_K):
            if ref.doc_id not in seen:
                seen.add(ref.doc_id)
                references.append(ref)

    # 3) 최종 답변 — 원 질문 + 합집합 근거 (조립은 shared 단일 함수)
    # 주의: 튜플 메시지 직접 전달이 의도적 — 이미 포맷된 문자열이라 ChatPromptTemplate에
    # 다시 넣으면 문서 본문의 '{'가 템플릿 변수로 오인돼 KeyError가 난다. LCEL로 바꾸지 말 것.
    final = llm.invoke(
        [("system", SYSTEM_PROMPT_BASE), ("user", build_rag_prompt(question, references))]
    )
    p, c = extract_usage(final)
    tokens_p, tokens_c = tokens_p + p, tokens_c + c

    return ChainResult(
        answer=StrOutputParser().invoke(final),
        sub_questions=sub_questions,
        references=references,
        tokens_prompt=tokens_p,
        tokens_completion=tokens_c,
    )
