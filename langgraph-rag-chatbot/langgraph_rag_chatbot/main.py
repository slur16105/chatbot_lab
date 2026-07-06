"""4단계 LangGraph RAG 챗봇 — 판단·재검색 루프 (FR-7). 핵심 비교 포인트.

실행: uv run uvicorn langgraph_rag_chatbot.main:app --port 8004

이 앱에는 이 단계의 흐름(그래프 호출 → 봉투)만 있다 (AD-1).
그래프 정의는 graph.py, 부품(검색·프롬프트·LLM 팩토리)은 전부 /shared.
"""

import time

import httpx
import ollama
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from langgraph_rag_chatbot.graph import run_graph
from shared.config.experiment import CORS_ORIGINS
from shared.db.retriever import RetrieverUnavailableError
from shared.schema.envelope import AskRequest, AskResponse, Metrics

app = FastAPI(title="langgraph-rag-chatbot", description="4단계: 판단·재검색 루프 (최대 3회)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,  # AD-5
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/ask")
def ask(req: AskRequest) -> AskResponse:
    start = time.perf_counter()  # AD-4: latency = 핸들러 전 구간 (전 라운드 포함)

    try:
        result = run_graph(req.question)
    except RetrieverUnavailableError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except (httpx.HTTPError, ConnectionError, ollama.ResponseError) as e:
        # ChatOllama 경유 장애 3종 (2.3 리뷰 교훈) — 전부 503
        raise HTTPException(status_code=503, detail=f"Ollama 연결/모델 오류: {e}") from e

    return AskResponse(
        answer=result.answer,
        references=result.references,   # 전 라운드 합집합 (AD-4)
        # sub_questions=[] — 분해는 3단계 전용
        iterations=result.iterations,   # 재검색 횟수 — 이 단계에서 처음 0이 아닐 수 있음
        metrics=Metrics(
            latency_ms=round((time.perf_counter() - start) * 1000),
            tokens_prompt=result.tokens_prompt,
            tokens_completion=result.tokens_completion,
        ),
    )
