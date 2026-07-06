"""Ollama LLM 호출 래퍼 — 4개 챗봇 공용 (AD-1: 모델 호출은 /shared에 1회 구현).

호출 파라미터(모델·temperature·max_tokens)는 shared/config/experiment.py 에서만 온다(AD-6).
토큰 집계(prompt_eval_count/eval_count)를 이 한 곳에서 처리해,
앱들은 토큰 필드 해석 코드를 각자 갖지 않는다. (다중 호출 시 합산은 호출자 책임.)

주의(리뷰 반영):
- ollama 응답 객체는 필드가 '생략'돼도 attribute가 None으로 존재하므로 `.get(k, 0)`이
  None을 반환한다 — 반드시 `or 0` 으로 방어 (프롬프트 캐시 적중 시 실제 발생).
- 타임아웃은 TIMEOUT_S(AD-6 단일값) — 무한 대기로 서버 스레드가 고갈되는 것을 방지.
- 연결 실패·모델 없음은 LLMUnavailableError 로 승격 — 앱이 503으로 매핑한다.
"""

from dataclasses import dataclass
from functools import lru_cache

import httpx
import ollama

from shared.config.experiment import LLM_MODEL, MAX_TOKENS, NUM_CTX, TEMPERATURE, TIMEOUT_S
from shared.config.settings import get_settings


class LLMUnavailableError(Exception):
    """Ollama에 도달할 수 없거나 모델이 없을 때 — 앱은 이를 503으로 매핑한다."""


@dataclass
class ChatResult:
    """LLM 1회 호출 결과. tokens_* 는 이 호출분 — 다중 호출 시 호출자가 합산."""

    content: str
    tokens_prompt: int
    tokens_completion: int


@lru_cache
def get_ollama_client() -> ollama.Client:
    """Ollama 클라이언트 공용 팩토리 — chat(여기)·embed(retriever)가 같은 인스턴스를 쓴다.

    타임아웃·host 설정이 두 곳으로 갈라지는 드리프트 방지 (AD-1, 2.2 리뷰 반영).
    """
    return ollama.Client(host=get_settings().ollama_host, timeout=TIMEOUT_S)


def extract_usage(msg) -> tuple[int, int]:
    """LangChain AIMessage에서 (input_tokens, output_tokens) 추출 — 3·4단계 공용.

    usage_metadata 부재·null 방어(.get or 0). 해석 규약이 앱마다 갈라지는 것 방지 (AD-1/AD-4).
    """
    u = getattr(msg, "usage_metadata", None) or {}
    return (u.get("input_tokens") or 0, u.get("output_tokens") or 0)


@lru_cache
def get_chat_ollama():
    """LangChain용 ChatOllama 공용 팩토리 — 3·4단계가 같은 설정을 쓴다 (AD-1/AD-6).

    실험 파라미터는 experiment.py 값만. ChatOllama는 timeout 파라미터가 없어
    client_kwargs로 전달 — 1·2단계 ollama.Client와 동일한 TIMEOUT_S 정렬 (2.3 리뷰).
    """
    from langchain_ollama import ChatOllama  # 3·4단계에서만 필요 — 지연 임포트

    from shared.config.experiment import NUM_CTX

    return ChatOllama(
        model=LLM_MODEL,
        temperature=TEMPERATURE,
        num_predict=MAX_TOKENS,
        num_ctx=NUM_CTX,
        base_url=get_settings().ollama_host,
        client_kwargs={"timeout": TIMEOUT_S},
    )


def chat(system_prompt: str, user_prompt: str) -> ChatResult:
    """시스템+사용자 프롬프트로 1회 응답 생성. 실험 파라미터는 AD-6 단일 정의 사용."""
    try:
        resp = get_ollama_client().chat(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            # num_ctx 명시 — 서버 기본값이 작으면 프롬프트가 조용히 잘리므로 (2.2 리뷰 반영)
            options={"temperature": TEMPERATURE, "num_predict": MAX_TOKENS, "num_ctx": NUM_CTX},
        )
    except (httpx.HTTPError, ConnectionError) as e:
        raise LLMUnavailableError(f"Ollama에 연결할 수 없습니다({get_settings().ollama_host}): {e}") from e
    except ollama.ResponseError as e:
        raise LLMUnavailableError(f"Ollama 오류(모델 '{LLM_MODEL}' 미설치?): {e}") from e

    return ChatResult(
        content=resp["message"]["content"],
        # 필드 생략 시 None이 오므로 `or 0` — .get 기본값만으로는 부족 (리뷰 High 반영)
        tokens_prompt=resp.get("prompt_eval_count", 0) or 0,
        tokens_completion=resp.get("eval_count", 0) or 0,
    )
