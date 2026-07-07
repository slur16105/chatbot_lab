"use client";

/* 비교 화면 — 단일 화면, 히스토리·설정·라우팅 없음 (EXPERIENCE.md IA).
   행동 규칙은 EXPERIENCE.md, 비주얼 토큰은 globals.css(DESIGN.md 이식)를 따른다. */

import { useCallback, useRef, useState } from "react";
import samples from "./sample-questions.json";
import expInfo from "./experiment-info.json"; // 빌드 시 experiment.py에서 추출 — 하드코딩 아님

/* ── 봇 구성 — 포트는 아키텍처 AD-5 고정값 (UI는 HTTP로만 안다) ── */
const BOTS = [
  {
    key: "plain",
    port: 8001,
    avatar: "💬",
    name: "Plain",
    tag: "기억력만 믿는 친구",
    loading: "기억을 더듬어 보는 중이에요",
  },
  {
    key: "basic",
    port: 8002,
    avatar: "📚",
    name: "Basic RAG",
    tag: "문서를 한 번 찾아보는 친구",
    loading: "문서를 한 번 찾아보는 중이에요",
  },
  {
    key: "langchain",
    port: 8003,
    avatar: "🔗",
    name: "LangChain RAG",
    tag: "질문을 쪼개서 보는 친구",
    loading: "하위 질문으로 나눠서 찾아보는 중이에요",
  },
  {
    key: "langgraph",
    port: 8004,
    avatar: "🧭",
    name: "LangGraph RAG ⭐",
    tag: "확신할 때까지 다시 찾는 친구",
    loading: "확신할 때까지 다시 찾는 중이에요",
  },
] as const;

type BotKey = (typeof BOTS)[number]["key"];

const TIMEOUT_MS = 120_000; // AD-6 TIMEOUT_S=120 — UI·eval 공용 단일값

/* AD-4 봉투 */
interface Envelope {
  answer: string;
  references: { doc_id: string; title: string; content: string }[];
  sub_questions: string[];
  iterations: number;
  metrics: { latency_ms: number; tokens_prompt: number; tokens_completion: number };
}

type PanelState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "done"; data: Envelope }
  | { status: "error" };

const GUIDE = "궁금한 걸 물어보면 네 친구가 각자 방식으로 대답해요 — 🎲를 눌러 예시 질문을 받아보세요";

export default function Page() {
  const [question, setQuestion] = useState("");
  const [panels, setPanels] = useState<Record<BotKey, PanelState>>({
    plain: { status: "idle" },
    basic: { status: "idle" },
    langchain: { status: "idle" },
    langgraph: { status: "idle" },
  });
  const [openRefs, setOpenRefs] = useState<Record<BotKey, boolean>>({
    plain: false,
    basic: false,
    langchain: false,
    langgraph: false,
  });
  // 재전송 시 진행 중 요청을 "무시"가 아니라 "중단(abort)" — 로컬 Ollama는 직렬 처리라
  // 낡은 요청이 큐를 점유하면 새 질문이 굶는다 (리뷰 High 반영)
  const generation = useRef(0);
  const controller = useRef<AbortController | null>(null);
  const lastQuestion = useRef("");

  /* 봉투 형상 최소 검증 — 비정상 200이 렌더 크래시로 4패널 전체를 죽이지 않게 (리뷰 반영, FR-17) */
  const isEnvelope = (d: unknown): d is Envelope => {
    const e = d as Envelope;
    return (
      !!e && typeof e.answer === "string" && Array.isArray(e.references) &&
      Array.isArray(e.sub_questions) && typeof e.iterations === "number" &&
      !!e.metrics && typeof e.metrics.latency_ms === "number"
    );
  };

  const askOne = useCallback(
    async (bot: (typeof BOTS)[number], q: string, gen: number, signal: AbortSignal) => {
      try {
        const res = await fetch(`http://localhost:${bot.port}/ask`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: q }),
          signal: AbortSignal.any([signal, AbortSignal.timeout(TIMEOUT_MS)]),
        });
        if (gen !== generation.current) return; // 교체됨 — 낡은 응답 폐기
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data: unknown = await res.json();
        if (gen !== generation.current) return;
        if (!isEnvelope(data)) throw new Error("봉투 형상 아님");
        setPanels((p) => ({ ...p, [bot.key]: { status: "done", data } }));
      } catch {
        if (gen !== generation.current) return;
        setPanels((p) => ({ ...p, [bot.key]: { status: "error" } }));
      }
    },
    [],
  );

  /* 전송: 4개 API 동시 fetch, 패널별 독립 도착 (FR-15) */
  const ask = useCallback(() => {
    const q = question.trim();
    if (!q) return;
    lastQuestion.current = q;
    generation.current += 1;
    const gen = generation.current;
    controller.current?.abort(); // 이전 세대 요청 실제 중단 (리뷰 High)
    controller.current = new AbortController();
    const signal = controller.current.signal;
    // 이전 결과·에러 전부 교체, 접기 상태 초기화 (기록 없음)
    setPanels({
      plain: { status: "loading" },
      basic: { status: "loading" },
      langchain: { status: "loading" },
      langgraph: { status: "loading" },
    });
    setOpenRefs({ plain: false, basic: false, langchain: false, langgraph: false });
    for (const bot of BOTS) void askOne(bot, q, gen, signal);
  }, [question, askOne]);

  /* 다시 시도: 해당 패널의 API만 재호출 (FR-17/UX-DR5) */
  const retry = useCallback(
    (bot: (typeof BOTS)[number]) => {
      if (!lastQuestion.current || !controller.current) return;
      setPanels((p) => ({ ...p, [bot.key]: { status: "loading" } }));
      void askOne(bot, lastQuestion.current, generation.current, controller.current.signal);
    },
    [askOne],
  );

  /* 🎲: 입력창을 채우기만 — 자동 전송 없음 (UX-DR10) */
  const rollDice = useCallback(() => {
    if (!samples.length) return; // 빈 샘플 방어 (리뷰 반영)
    const pick = samples[Math.floor(Math.random() * samples.length)];
    setQuestion(pick.question);
  }, []);

  return (
    <div className="frame">
      <header className="header">
        <div className="logo" aria-hidden="true">
          🧪
        </div>
        <h1 className="title">chatbot_lab — RAG 비교 실험실</h1>
        <div className="env-chips" aria-label="실험 조건">
          <span className="chip">🧠 {expInfo.llm}</span>
          <span className="chip">🧲 {expInfo.embed}</span>
          <span className="chip">🗂 {expInfo.dataset}</span>
          <span className="chip">📄 top-k {expInfo.top_k}</span>
        </div>
      </header>

      <main className="grid">
        {BOTS.map((bot) => {
          const state = panels[bot.key];
          return (
            <section key={bot.key} className="panel" aria-label={bot.name.replace(" ⭐", "")}>
              <div className="panel-head">
                <div className={`avatar ${bot.key}`} aria-hidden="true">
                  {bot.avatar}
                </div>
                <div>
                  <div className="bot-name">{bot.name}</div>
                  <div className="bot-tag">{bot.tag}</div>
                </div>
              </div>

              {/* aria-live는 비동기 "도착"만 알린다 — 사용자가 직접 여닫는 참조 목록까지
                  재낭독하지 않도록 답변 영역에만 건다 (리뷰 반영, UX-DR8) */}
              <div className="panel-body">
                {state.status === "idle" && <p className="bubble guide">{GUIDE}</p>}

                {state.status === "loading" && (
                  <div className="loading-wrap">
                    <div className="dots" aria-hidden="true">
                      <span className="dot" />
                      <span className="dot" />
                      <span className="dot" />
                    </div>
                    <div className="loading-main">답변 생성 중…</div>
                    <div className="loading-sub">{bot.loading}</div>
                  </div>
                )}

                {state.status === "error" && (
                  <div className="bubble error-bubble">
                    😵 응답 실패 —{" "}
                    <button type="button" className="retry-btn" onClick={() => retry(bot)}>
                      다시 시도
                    </button>
                  </div>
                )}

                {state.status === "done" && (
                  <div aria-live="polite" style={{ display: "contents" }}>
                    {/* 재검색 배지 — 답이 보이기 전에 과정이 먼저 (DESIGN badge-loop) */}
                    {bot.key === "langgraph" && state.data.iterations > 0 && (
                      <span className="badge-loop">🔄 재검색 {state.data.iterations}회</span>
                    )}

                    <p className={`bubble${bot.key === "langgraph" ? " best" : ""}`}>
                      {state.data.answer}
                    </p>

                    {/* Plain 자기 고백 힌트 (UX-DR4) */}
                    {bot.key === "plain" && (
                      <p className="bubble hint">🤔 문서를 찾아보지 않고 기억으로만 대답했어요</p>
                    )}

                    {/* LangChain 하위질문 sub 말풍선 (UX-DR7) */}
                    {bot.key === "langchain" &&
                      state.data.sub_questions.map((sq, i) => (
                        <p key={i} className="bubble sub">
                          🔍 {sq}
                        </p>
                      ))}

                    {/* 참조 문서 접기/펼치기 — 기본 접힘, button+aria-expanded (UX-DR6) */}
                    {bot.key !== "plain" && state.data.references.length > 0 && (
                      <>
                        <button
                          type="button"
                          className="refs-toggle"
                          aria-expanded={openRefs[bot.key]}
                          onClick={() => setOpenRefs((o) => ({ ...o, [bot.key]: !o[bot.key] }))}
                        >
                          {openRefs[bot.key] ? "▾" : "▸"} 📄 참조 문서 {state.data.references.length}건
                        </button>
                        {openRefs[bot.key] && (
                          <div className="refs-list">
                            {state.data.references.map((r) => (
                              <span key={r.doc_id} className={`ref-pill ${bot.key}`}>
                                {r.title}
                              </span>
                            ))}
                          </div>
                        )}
                      </>
                    )}
                  </div>
                )}
              </div>

              {/* 지표 푸터 — 로딩 중에도 자리 유지 (FR-16) */}
              <div className="metrics">
                {state.status === "done" ? (
                  <>
                    <span className="chip">⏱ {(state.data.metrics.latency_ms / 1000).toFixed(1)}초</span>
                    <span className="chip">
                      🎫 {state.data.metrics.tokens_prompt + state.data.metrics.tokens_completion}
                    </span>
                    {bot.key !== "plain" && (
                      <span className="chip">📄 {state.data.references.length}건</span>
                    )}
                  </>
                ) : (
                  <>
                    <span className="chip">⏱ {state.status === "loading" ? "생각 중" : "—"}</span>
                    <span className="chip">🎫 —</span>
                  </>
                )}
              </div>
            </section>
          );
        })}
      </main>

      <div className="ask-bar-wrap">
        <form
          className="ask-bar"
          onSubmit={(e) => {
            e.preventDefault();
            ask();
          }}
        >
          <span className="ask-emoji" aria-hidden="true">
            ✨
          </span>
          <input
            className="ask-input"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="네 친구에게 같은 질문을 던져보세요"
            aria-label="질문 입력"
          />
          <button type="button" className="btn-random" onClick={rollDice} aria-label="예시 질문 채우기">
            🎲 랜덤 질문
          </button>
          <button type="submit" className="btn-send">
            전송 ➤
          </button>
        </form>
      </div>
    </div>
  );
}
