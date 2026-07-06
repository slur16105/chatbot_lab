"""1단계 Plain 챗봇 — 검색 없이 LLM 지식만으로 응답하는 기준선 (FR-4).

실행: uv run uvicorn plain_chatbot.main:app --port 8001

이 앱에는 이 단계의 흐름(질문 → LLM → 봉투)만 있다 (AD-1).
- 검색·리트리버·Supabase 접근 없음 — 그것이 이 단계의 비교 포인트.
- 봉투(AD-4)·실험 파라미터(AD-6)·LLM 호출(shared.llm)은 전부 /shared에서 임포트.
"""

import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from shared.config.experiment import CORS_ORIGINS
from shared.llm import LLMUnavailableError, chat
from shared.prompts import SYSTEM_PROMPT_BASE
from shared.schema.envelope import AskRequest, AskResponse, Metrics

app = FastAPI(title="plain-chatbot", description="1단계: LLM 지식만으로 응답 (기준선)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,  # AD-5: comparison-ui(:3000)만 허용
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/ask")
def ask(req: AskRequest) -> AskResponse:
    start = time.perf_counter()  # AD-4: latency = 서버 핸들러 전 구간

    try:
        result = chat(SYSTEM_PROMPT_BASE, req.question)
    except LLMUnavailableError as e:
        # 인프라 문제(Ollama 다운·모델 없음)는 앱 버그(500)와 구분해 503으로 (리뷰 반영)
        raise HTTPException(status_code=503, detail=str(e)) from e

    return AskResponse(
        answer=result.content,
        # references/sub_questions/iterations 는 봉투 기본값([]/[]/0) — Plain 단계는 해당 없음
        metrics=Metrics(
            latency_ms=round((time.perf_counter() - start) * 1000),
            tokens_prompt=result.tokens_prompt,
            tokens_completion=result.tokens_completion,
        ),
    )
