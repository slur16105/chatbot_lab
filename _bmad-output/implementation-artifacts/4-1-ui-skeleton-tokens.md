---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 4.1: 화면 뼈대와 디자인 토큰

Status: review

## Story

As a 제작자,
I want DESIGN.md 토큰이 적용된 단일 화면 뼈대(헤더+4패널+입력 바)를,
So that 이후 컴포넌트가 확정된 시각 규칙 위에 일관되게 올라간다.

## Acceptance Criteria

1. Next.js 16(App Router) comparison-ui가 :3000에서 크림 캔버스·4열 그리드(1360px 중앙)·하단 고정 입력 바를 렌더링 (UX-DR3)
2. DESIGN.md 팔레트·라운드·그림자·시스템 폰트가 CSS 변수로 정의, 하드코딩 색상 없음 (UX-DR1)
3. 4패널에 봇별 아바타(💬📚🔗🧭)·이름·별명·계열색 표시
4. 초기 안내 문구가 Voice/Tone 규칙대로 표시 (UX-DR4)
5. 모바일 대응 코드 없음 (데스크톱 전용 확정)

## Dev Notes

- create-next-app 16(App Router, TS, Tailwind/ESLint 미사용 — DESIGN.md가 "UI 시스템 없이 커스텀 CSS" 확정).
- 토큰: DESIGN.md frontmatter를 globals.css :root 변수로 1:1 이식. 별명: Plain "기억력만 믿는 친구" 류(EXPERIENCE Voice/Tone).
- 신규 의존성: next/react — Epic 4 계획 스택(AD-2 Next.js 16), 사용자 논스톱 승인 범위.
- 검증: npm run build + SSR HTML curl 단언(토큰·구조·문구), 시각 확인은 아침 사용자 리뷰.

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- create-next-app 16.2.10 (TS·App Router·Tailwind/ESLint 미사용), 빌드 정적 프리렌더 성공
- SSR 단언: 구조(그리드·입력바·타이틀)·4패널(아바타·이름·별명)·안내 문구·aria-live 전부 존재
- 빌드 CSS 실물: --surface-canvas:#fdf8f3 등 토큰 변수 존재, @media 0건, repeat(4,1fr) 존재

### Completion Notes List

- AC-1~5 충족 (SSR·CSS 단언 기준). 시각 확인(브라우저)은 사용자 아침 리뷰 항목.
- DESIGN.md frontmatter 토큰을 globals.css :root로 1:1 이식 — 컴포넌트 스타일은 전부 var() 경유.
- 검증 스크립트 자체 버그 1건 있었음(Next16 CSS 경로가 chunks/) — 실물 재확인으로 해소.

### File List

- comparison-ui/ (신규 Next.js 16 앱): app/globals.css·layout.tsx·page.tsx, scripts/copy-samples.mjs, package.json(prebuild 복사)
- 스캐폴드 잔재 제거(README·svg·기본 css)

## Change Log

- 2026-07-07: 4.1 구현 — 토큰·뼈대·SSR 검증. Status → review.
