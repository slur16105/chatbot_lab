---
baseline_commit: 54da4b4bddbab2a4642ea8549ed76f29513f9a20
---

# Story 3.6: 하이브리드 검색 실험 — 의미+키워드(RRF)로 recall을 올리면 정답률이 따라오는가

Status: done

## Story

As a 제작자,
I want 의미 검색에 키워드(고유명사) 검색을 결합한 하이브리드 검색을,
So that "프레임워크 교체보다 검색 개선이 먼저"라는 실무 우선순위 가설을 검증한다.

## Acceptance Criteria

1. documents에 키워드 색인(fts) 추가 — 재임베딩 없이, 라틴 문자(고유명사) 추출 기반(한국어 형태소 분석기 미도입의 정직한 한계 문서화)
2. hybrid_match_documents SQL 함수(의미 상위 20 + 키워드 상위 20 → RRF 결합) — search_path 고정(1.4 교훈)
3. 리트리버가 SEARCH_MODE 설정(experiment.py)으로 semantic/hybrid 전환 — 4봇 동시 적용(공정성)
4. k=4·40문항으로 재실험, 동일 40문항의 semantic 결과와 recall·정답률 대조
5. 결과에 따라 기본값 결정·기록 (하이브리드 우세 시 표준 채택 — 사용자 의향 반영)

## Dev Notes

- 배경: learning-notes-epic3.md §10·11. 예측: recall 82%(basic, 동일 40문항 k=4 기준) → 90%+.
- 키워드 쪽 설계: 'simple' 구성 + 라틴 문자만 추출(정규식) — 한국어 조사 문제를 우회하고 고유명사 매칭에 집중. 라틴 토큰이 없는 질문은 의미 검색만(자동 폴백).
- RRF: 1/(50+rank) 합산, 각 축 상위 20 → 최종 k.

## Dev Agent Record

### Agent Model Used

claude-fable-5 (구현) / claude-opus-4-8 (채점)

### Debug Log References

- fts 생성 컬럼(라틴 추출)+GIN 인덱스+hybrid_match_documents(RRF) 마이그레이션 2건 적용 (search_path 고정 — 내장 함수 pg_catalog 한정 필요했음)
- 단독 검증: 키워드 쿼리 추출·라틴 없는 질문 의미 폴백 정상
- 40문항 실측: basic recall 82→71%(정답률 55→48), langchain/langgraph는 소폭 변동

### Completion Notes List

- **AC-1~4 충족**, **AC-5: 예측 반증 → 기본값 semantic 유지 결정.** 무가중 RRF에서 흔한 영단어 키워드 매칭이 잡동사니를 상위로 밀어 의미 축의 gold를 밀어냄(Money→Music Connection 사례). 개별 승리(Judd·LA 박물관·Galo)는 실재하나 net 마이너스.
- 사용자 의향("표준 채택")은 "우세 시" 조건부였음 — 데이터가 반대라 정직하게 미채택. 인프라는 보존, 가중 RRF 튜닝을 deferred로.
- 상세: docs/learning-notes-epic3.md §12.

### File List

- shared/db/schema.sql (수정 — fts·hybrid 함수 기록) / shared/db/retriever.py (SEARCH_MODE 분기) / shared/config/experiment.py (SEARCH_MODE, 기본 semantic)
- Supabase migrations: story_3_6_fts_column, story_3_6_hybrid_function
- 산출물: responses/judgments/metrics-20260707-002253-* (비커밋)

## Change Log

- 2026-07-07: 실험 완료 — 예측 반증(무가중 하이브리드 열세), semantic 기본 유지, 인프라 보존. Status → done.
