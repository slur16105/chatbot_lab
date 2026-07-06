"""3단계 LangChain RAG 챗봇 — 하위 질문 분해 → 다중 검색 → 응답 (FR-6).

실행: uv run uvicorn langchain_rag_chatbot.main:app --port 8003

이 앱에는 이 단계의 흐름(체인 호출 → 봉투)만 있다 (AD-1).
체인 정의는 chain.py, 부품(검색·프롬프트·파라미터)은 전부 /shared.
"""

import time

import httpx
import ollama
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from langchain_rag_chatbot.chain import run_chain
from shared.config.experiment import CORS_ORIGINS
from shared.db.retriever import RetrieverUnavailableError
from shared.schema.envelope import AskRequest, AskResponse, Metrics

app = FastAPI(title="langchain-rag-chatbot", description="3단계: 체인 + 하위질문 분해")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,  # AD-5
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/ask")
def ask(req: AskRequest) -> AskResponse:
    start = time.perf_counter()  # AD-4: latency = 핸들러 전 구간 (분해+검색들+최종 LLM)

    try:
        result = run_chain(req.question)
    except RetrieverUnavailableError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except (httpx.HTTPError, ConnectionError, ollama.ResponseError) as e:
        # ChatOllama 경유 장애 3종(리뷰 반영): ollama 클라이언트는 접속 거부를 빌트인
        # ConnectionError로 변환하고, 모델 미설치는 ollama.ResponseError로 온다 — 전부 503
        raise HTTPException(status_code=503, detail=f"Ollama 연결/모델 오류: {e}") from e

    return AskResponse(
        answer=result.answer,
        references=result.references,      # 전체 라운드 합집합 (AD-4)
        sub_questions=result.sub_questions,  # FR-6 — 이 단계에서 처음 채워짐
        # iterations=0 — 재검색 루프는 4단계 전용
        metrics=Metrics(
            latency_ms=round((time.perf_counter() - start) * 1000),
            tokens_prompt=result.tokens_prompt,
            tokens_completion=result.tokens_completion,
        ),
    )
