---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.2: 질문 전송과 4패널 독립 도착

Status: done

## Acceptance Criteria

1. 전송 시 4개 API(:8001~8004) 동시 fetch, 각 패널 독립 도착 (FR-15, UX-DR5)
2. 로딩 중 타이핑 점 + 봇별 로딩 문구
3. 지표 푸터 ⏱·🎫(·📄) 봉투 metrics로 채움 (FR-16)
4. 새 질문 전송 시 이전 결과 전부 교체 (기록 없음)
5. 패널 도착 aria-live="polite" (UX-DR8)


### Review Findings (2026-07-07 — UI 통합 리뷰, 패치 12건 일괄 적용)

- [x] [High] 재전송 시 이전 fetch 미중단 → 로컬 Ollama 큐 점유로 새 질문 기아 — AbortController 세대 교체+AbortSignal.any
- [x] [Med] 비정상 200 응답이 렌더 크래시로 4패널 전멸(FR-17 구멍) — isEnvelope 형상 검증→error 강등
- [x] [Med] run_all UI 미감시(즉사·npm 부재 침묵) — 헬스 대기+poll 감지+FileNotFoundError 안내
- [x] [Med] SIGKILL 시 next dev 고아 — 프로세스 그룹(start_new_session+killpg)
- [x] [Med] 포트/UI_PORT 하드코딩 — PORT_UI 단일 정의 사용, UI 상수엔 수동 동기화 주석
- [x] [Med] sample-questions.json 커밋으로 이중 소유 — gitignore+untrack(단일 소유자 AR-13)
- [x] [Low] globals.css 하드코딩 색 4곳 — 파생 토큰 승격(--text-on-accent·--text-chip)
- [x] [Low] copy-samples 원인불명 실패/rollDice 빈 배열/aria ⭐낭독/aria-live 범위/메시지 거짓말 — 각각 수정
- [x] **[검증 중 발견·수정] run_all 상주 모드 signal.pause()가 SIGCHLD에 깨어나 봇 1개 사망 시 전체 종료 — FR-17 정반대 동작. sleep 루프로 교체 후 격리 재검증 통과**

## Dev Notes

- 구현: page.tsx ask() — Promise 4개 병렬, 세대 카운터로 재전송 시 낡은 응답 폐기(EXPERIENCE [ASSUMPTION] 확정), AbortSignal.timeout(120s).
- 검증: 봇 4종 기동 후 실제 질의 — 하이브리드 실험 종료 후 수행(실험 오염 방지).

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- 검증 로그는 4.1 문서와 공통(빌드·SSR)·본 문서 노트 참조

### Completion Notes List

- AC-1/4/5: 동시 fetch·세대 교체(+실제 abort)·aria-live 구현, 봉투 형상 검증 추가. CORS 실검증(:3000 origin으로 봇 200 확인).
- AC-2/3: 로딩 점·봇별 문구·지표 칩 구현 — CSR 동작이라 시각 확인은 아침 사용자 리뷰 항목(코드·타입 검증 완료).

### File List

- comparison-ui/app/page.tsx (핵심 로직)

## Change Log

- 2026-07-07: 구현+리뷰 반영 완료. Status → done.
