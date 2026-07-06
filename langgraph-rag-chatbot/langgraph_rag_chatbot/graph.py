"""4단계 LangGraph StateGraph — 검색→판단→재작성→재검색 루프, 최대 3회 (FR-7).

이 프로젝트의 핵심 비교 포인트. 스파인의 상태도 그대로:
  [*] → 검색 → 판단 → (부족 & 반복<3) 질의재작성 → 검색 …
                판단 → (충분 or 반복=3) 답변생성 → [*]

- langgraph.prebuilt 금지 (AD-2) — StateGraph 노드·엣지 직접 정의.
- 검색: shared retriever, LLM: shared get_chat_ollama, 프롬프트: shared/prompts (AD-1/6).
- iterations = 재검색 횟수(재작성→검색 사이클 수, 최초 검색 제외) (AD-4).
"""

from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, StateGraph

from shared.config.experiment import MAX_ITERATIONS, TOP_K
from shared.context import build_context, build_rag_prompt
from shared.db.retriever import retrieve
from shared.llm import extract_usage, get_chat_ollama
from shared.prompts import JUDGE_PROMPT, REWRITE_PROMPT, SYSTEM_PROMPT_BASE
from shared.schema.envelope import Reference


class GraphState(TypedDict):
    question: str          # 원 질문 (불변)
    query: str             # 이번 라운드 검색 질의
    queries: list[str]     # 지금까지 쓴 질의 (재작성 프롬프트 참고용 + 중복 질의 감지)
    references: list[Reference]  # 전 라운드 합집합 (doc_id 무중복, 순서 유지)
    iterations: int        # 재검색 횟수 (최초 검색 제외)
    sufficient: bool
    stalled: bool          # 재검색이 새 문서를 못 늘림 — 공회전 조기 종료 (리뷰 반영)
    answer: str
    tokens_prompt: int
    tokens_completion: int


@dataclass
class GraphResult:
    answer: str
    references: list[Reference]
    iterations: int
    tokens_prompt: int
    tokens_completion: int


def _invoke(system: str, user: str):
    """튜플 메시지 직접 전달 — 이미 포맷된 문자열을 템플릿에 재통과시키지 않는다 (2.3 교훈)."""
    return get_chat_ollama().invoke([("system", system), ("user", user)])


def _judge_verdict(verdict: str) -> bool:
    """판단 출력 → 충분 여부. 부정 표현("불충분"/"충분하지 않다")을 충분으로 오판하지 않는다 (리뷰 반영)."""
    v = verdict.strip()
    if "부족" in v or "불충분" in v or "충분하지" in v or "충분치" in v:
        return False
    return True  # "충분" 포함·모호 출력은 충분 취급 — 루프 낭비 방지


def node_search(state: GraphState) -> dict:
    refs = list(state["references"])
    seen = {r.doc_id for r in refs}
    for ref in retrieve(state["query"], k=TOP_K):
        if ref.doc_id not in seen:
            seen.add(ref.doc_id)
            refs.append(ref)
    added = len(refs) - len(state["references"])
    # 재검색인데 새 문서가 0건 = 공회전 — 같은 컨텍스트로 판단해봐야 결과가 같으므로 조기 종료 신호
    stalled = state["iterations"] > 0 and added == 0
    if stalled:
        print(f"[검색 {state['iterations']}] 새 문서 0건 — 공회전 감지, 조기 답변", flush=True)  # AR-12
    return {"references": refs, "queries": state["queries"] + [state["query"]], "stalled": stalled}


def node_judge(state: GraphState) -> dict:
    context = build_context(state["references"])
    msg = _invoke(SYSTEM_PROMPT_BASE, JUDGE_PROMPT.format(question=state["question"], context=context))
    p, c = extract_usage(msg)
    verdict = str(msg.content).strip()
    sufficient = _judge_verdict(verdict)
    # AR-12: 판단 + 컨텍스트 규모(절단 진단용) 로그
    print(f"[판단 {state['iterations']}] {verdict!r} → {'충분' if sufficient else '부족'} (문서 {len(state['references'])}건, {len(context)}자)", flush=True)
    return {
        "sufficient": sufficient,
        "tokens_prompt": state["tokens_prompt"] + p,
        "tokens_completion": state["tokens_completion"] + c,
    }


def node_rewrite(state: GraphState) -> dict:
    msg = _invoke(
        SYSTEM_PROMPT_BASE,
        REWRITE_PROMPT.format(
            question=state["question"],
            context=build_context(state["references"]) or "(없음)",
            queries="\n".join(state["queries"]),
        ),
    )
    p, c = extract_usage(msg)
    # 파싱 방어(리뷰 반영): 헤더 줄(':'로 끝남)·따옴표 제거, 이미 쓴 질의는 건너뛰고 다음 줄 시도
    candidates = [
        ln.strip().strip('"“”')
        for ln in str(msg.content).splitlines()
        if ln.strip() and not ln.strip().endswith(":")
    ]
    new_query = next((q for q in candidates if q not in state["queries"]), state["question"])
    print(f"[재작성 {state['iterations'] + 1}] {new_query}", flush=True)  # AR-12
    return {
        "query": new_query,
        "iterations": state["iterations"] + 1,  # 재검색 횟수 증가 (이후 search 재진입)
        "tokens_prompt": state["tokens_prompt"] + p,
        "tokens_completion": state["tokens_completion"] + c,
    }


def node_answer(state: GraphState) -> dict:
    msg = _invoke(SYSTEM_PROMPT_BASE, build_rag_prompt(state["question"], state["references"]))
    p, c = extract_usage(msg)
    return {
        "answer": str(msg.content),
        "tokens_prompt": state["tokens_prompt"] + p,
        "tokens_completion": state["tokens_completion"] + c,
    }


def _route_after_judge(state: GraphState) -> str:
    if state["sufficient"] or state["iterations"] >= MAX_ITERATIONS or state["stalled"]:
        return "answer"  # 충분·상한 도달·공회전 → 수집된 컨텍스트로 답변 (FR-7 + 리뷰 반영)
    return "rewrite"


def build_graph():
    g = StateGraph(GraphState)
    g.add_node("search", node_search)
    g.add_node("judge", node_judge)
    g.add_node("rewrite", node_rewrite)
    g.add_node("answer", node_answer)
    g.set_entry_point("search")
    g.add_edge("search", "judge")
    g.add_conditional_edges("judge", _route_after_judge, {"answer": "answer", "rewrite": "rewrite"})
    g.add_edge("rewrite", "search")
    g.add_edge("answer", END)
    return g.compile()


_GRAPH = build_graph()


def run_graph(question: str) -> GraphResult:
    final = _GRAPH.invoke(
        {
            "question": question,
            "query": question,  # 최초 검색은 원 질문 그대로
            "queries": [],
            "references": [],
            "iterations": 0,
            "sufficient": False,
            "stalled": False,
            "answer": "",
            "tokens_prompt": 0,
            "tokens_completion": 0,
        }
    )
    return GraphResult(
        answer=final["answer"],
        references=final["references"],
        iterations=final["iterations"],
        tokens_prompt=final["tokens_prompt"],
        tokens_completion=final["tokens_completion"],
    )
