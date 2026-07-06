"""공통 응답 봉투 (아키텍처 AD-4) — 4개 챗봇의 유일한 응답 형식.

이 모델은 이 파일 1곳에만 정의하고 4개 앱이 임포트한다.
UI(comparison-ui)와 평가(shared/eval)는 이 봉투만 알면 된다.

값 의미론 (측정 기준 단일화 — AD-4):
- references         : 답변 생성에 투입된 전체 검색 결과 합집합 (doc_id 기준 중복 제거,
                       검색 순서 유지). Plain 단계는 항상 [].
- sub_questions      : LangChain 단계의 하위 질문 목록. 해당 없으면 [].
- iterations         : 재검색 횟수 (최초 검색 제외). Plain/Basic은 항상 0.
- metrics.latency_ms : 서버 핸들러 시작 → 봉투 조립 직전 구간. 4개 앱이 동일 방식으로
                       측정해 비교 공정성을 유지한다 (미들웨어·직렬화 구간 제외).
- metrics.tokens_*   : 해당 요청의 모든 LLM 호출 합산.

null 금지 — 해당 없는 필드는 빈 배열/0 (기본값으로 강제). metrics는 필수
(빠뜨리면 지표 0짜리 가짜 봉투가 되므로 기본값을 주지 않는다 — 리뷰 반영).
"""

from pydantic import BaseModel, field_validator


class AskRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def _strip_and_require_content(cls, v: str) -> str:
        """공백 제거 후 비어 있으면 422 — 빈 질문이 LLM까지 가는 것을 차단 (리뷰 반영)."""
        v = v.strip()
        if not v:
            raise ValueError("question은 비어 있을 수 없습니다")
        return v


class Reference(BaseModel):
    """검색된 근거 문단 1건. doc_id는 데이터셋 기준 문자열 식별자 (bigint 내부 id 노출 금지 — AD-3)."""

    doc_id: str
    title: str
    content: str


class Metrics(BaseModel):
    latency_ms: int = 0
    tokens_prompt: int = 0
    tokens_completion: int = 0


class AskResponse(BaseModel):
    answer: str
    references: list[Reference] = []
    sub_questions: list[str] = []
    iterations: int = 0
    metrics: Metrics  # 필수 — 각 앱이 실측값을 반드시 채운다
