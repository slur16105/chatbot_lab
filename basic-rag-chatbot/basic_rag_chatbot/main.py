"""2단계 Basic RAG 챗봇 — 벡터 검색 1회 → 컨텍스트 삽입 → 응답 (FR-5).

실행: uv run uvicorn basic_rag_chatbot.main:app --port 8002

이 앱에는 이 단계의 흐름(질문 → 검색 1회 → LLM → 봉투)만 있다 (AD-1).
- 검색은 shared/db/retriever(match_documents RPC)로만 — 프레임워크 벡터스토어 없음 (AD-3).
- 컨텍스트 조립은 shared/context 단일 함수 (AD-6) — Plain(2.1)과의 차이는 검색 유무뿐.
"""

import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from shared.config.experiment import CORS_ORIGINS
from shared.context import build_rag_prompt
from shared.prompts import SYSTEM_PROMPT_BASE
from shared.db.retriever import RetrieverUnavailableError, retrieve
from shared.llm import LLMUnavailableError, chat
from shared.schema.envelope import AskRequest, AskResponse, Metrics

app = FastAPI(title="basic-rag-chatbot", description="2단계: 벡터 검색 1회 → 응답")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,  # AD-5
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/ask")
def ask(req: AskRequest) -> AskResponse:
    start = time.perf_counter()  # AD-4: latency = 핸들러 전 구간 (검색 + LLM 포함)

    try:
        references = retrieve(req.question)
        result = chat(SYSTEM_PROMPT_BASE, build_rag_prompt(req.question, references))
    except (RetrieverUnavailableError, LLMUnavailableError) as e:
        raise HTTPException(status_code=503, detail=str(e)) from e

    return AskResponse(
        answer=result.content,
        references=references,  # 검색 1회 결과 그대로 (AD-4 합집합 의미론)
        # sub_questions=[] / iterations=0 — 이 단계는 분해·재검색 없음
        metrics=Metrics(
            latency_ms=round((time.perf_counter() - start) * 1000),
            tokens_prompt=result.tokens_prompt,
            tokens_completion=result.tokens_completion,
        ),
    )
