---
baseline_commit: 4b999cb1f6cbc2c4286d72f8d5eef96f6aa11f00
---
# Story 1.1: 프로젝트 기반 셋업

Status: done

## Story

As a 제작자(Slur),
I want uv workspace·환경설정·폴더 뼈대가 한 번에 준비되기를,
so that 이후 모든 스토리가 동일한 기반 위에서 바로 시작할 수 있다.

## Acceptance Criteria

1. **Given** 빈 저장소(문서만 존재) **When** 루트 pyproject.toml(uv workspace)과 아키텍처 Structural Seed의 폴더 뼈대를 생성하고 `uv sync`를 실행하면 **Then** AD-2 스택(FastAPI, LangChain 1.x, langchain-ollama, LangGraph 1.2.x)이 루트에서 버전 핀으로 설치된다
2. **And** `.env.example`(SUPABASE_URL, SUPABASE_KEY, OLLAMA_HOST)이 존재하고 `.env`는 gitignore로 차단된다 (AR-7/NFR-4)
3. **And** `/shared/config`의 settings 로더가 루트 `.env`를 읽어 값을 반환하는 것이 확인 스크립트로 검증된다
4. **And** README에 실행 준비 절차(Ollama 모델 pull 포함)가 기록된다 (NFR-2)

## Tasks / Subtasks

- [x] Task 1: uv workspace 루트 구성 (AC: 1)
  - [x] 루트 `pyproject.toml` — `[tool.uv.workspace] members = ["plain-chatbot", "basic-rag-chatbot", "langchain-rag-chatbot", "langgraph-rag-chatbot", "shared"]`
  - [x] `.python-version` = 3.13 (uv가 자동 설치)
  - [x] 버전 핀은 루트에서 관리 (AD-8) — 아래 "확정 버전 핀" 사용
- [x] Task 2: 폴더 뼈대 생성 (AC: 1)
  - [x] Structural Seed 트리 그대로: 4개 챗봇 폴더(각각 최소 pyproject.toml + 빈 패키지), `shared/{config,schema,data,db,indexing,eval}`, `comparison-ui`는 빈 폴더+`.gitkeep`(Next.js 초기화는 Story 4.1)
  - [x] 각 챗봇 폴더 pyproject는 workspace 멤버 최소 구성 (shared 의존 선언)
- [x] Task 3: 환경설정 단일화 (AC: 2, 3)
  - [x] 루트 `.env.example` 작성 (SUPABASE_URL, SUPABASE_KEY, OLLAMA_HOST=http://localhost:11434)
  - [x] `.gitignore`에 `.env` 차단 확인 (기존 항목 검증)
  - [x] `shared/config/settings.py` — pydantic-settings 또는 dotenv 기반 로더, 루트 .env만 읽음 (AD-7). 앱별 .env 금지 원칙을 docstring에 명시
  - [x] 확인 스크립트 `shared/config/check_env.py` — 로더로 3개 키 읽어 출력(값은 마스킹)
- [x] Task 4: `uv sync` 실행·검증 (AC: 1)
  - [x] 설치 성공 + `uv run python -c "import fastapi, langchain, langgraph, langchain_ollama"` 통과
- [x] Task 5: README 실행 준비 절차 (AC: 4)
  - [x] Ollama 설치·모델 pull(`llama3.1:8b`, `bge-m3`), uv 설치, `uv sync`, `.env` 작성 절차
  - [x] 수작업 단계(Supabase 프로젝트 생성)는 Story 1.4에서 안내 예정임을 명시


### Review Findings

- [x] [Review][Patch] check_env가 항상 성공 출력 — 실패 경로 추가(.env 부재/OLLAMA_HOST 공백 시 exit 1, Supabase 공란은 경고만) [shared/config/check_env.py:18]
- [x] [Review][Patch] 비밀 값 마스킹이 짧은 키의 대부분을 노출 — 앞 4자만 표시로 변경 [shared/config/check_env.py:12]
- [x] [Review][Patch] 의존 방향 메타데이터 역전 해소 — 챗봇 멤버 4개를 루트 [project].dependencies에서 dependency-groups로 이동, 각 챗봇은 chatbot-lab 의존 선언(Task 2 취지 이행) [pyproject.toml:20]
- [x] [Review][Patch] 챗봇 4개 pyproject description 복붙 오류 — 단계별 설명으로 수정 [plain-chatbot/pyproject.toml:4]
- [x] [Review][Patch] pydantic-settings만 열린 핀(>=2.6) — 설치본 기준 정확 핀 [pyproject.toml:15]
- [x] [Review][Patch] README 아키텍처 경로가 리터럴 '...' + ollama serve 안내 보완 [README.md:49]
- [x] [Review][Defer] ROOT_DIR가 editable 설치 전제 — 로컬 워크스페이스 전용 프로젝트라 현 범위에서 비활성 시나리오, 배포(2차) 시 재검토 [shared/config/settings.py:14] — deferred
- [x] [Review][Defer] 테스트/린트 도구 부재 — 스파인이 의도적으로 미결 처리한 항목(에픽 단계 결정 권장), 준비 점검 Minor에도 기록됨 — deferred

## Dev Notes

### 확정 버전 핀 (2026-07-06 웹 재확인 완료 — AD-2 "착수 시 재확인" 이행)

```
python = 3.13 (uv python install; langchain/langgraph 1.x가 3.13까지 공식 지원, 3.14 미지원 표기 — 시스템 python3는 3.14이므로 반드시 uv 관리 3.13 사용)
fastapi==0.139.0
uvicorn==0.50.0
langchain==1.3.11
langchain-core==1.4.8 (langchain-ollama 요구 범위와 호환)
langchain-ollama==1.1.0
langgraph==1.2.7
pydantic==2.13.4
pydantic-settings (settings 로더용, 최신)
supabase==2.31.0 (RPC 호출 client.rpc()로 충분 — psycopg 불필요)
python-dotenv==1.2.2
httpx==0.28.1
ollama==0.6.2
```

### 아키텍처 가드레일 (위반 금지)

- **AD-7**: .env는 루트 1개만. 읽기는 shared settings 로더로만. 코드에 리터럴 금지.
- **AD-8**: 가상환경/버전 관리는 uv workspace 단일. 폴더별 requirements.txt 만들지 말 것.
- **AD-1**: 이 스토리에서 챗봇 폴더에는 로직을 넣지 않는다 — 뼈대만. shared/config에 실험 파라미터(AD-6)는 Story 2.1에서 추가하므로 지금은 settings 로더만.
- **AD-9**: shared/data는 빈 폴더로 생성 (파일은 Story 1.2~1.3에서).
- **Git 규칙**: 커밋 형식 `타입: 요약`. 이 스토리 완료 시 커밋.
- 로컬 환경 확인됨: ollama(llama3.1:8b 4.9GB, bge-m3 1.2GB pull 완료), uv 0.11.26 설치 완료, 시스템 python 3.14(사용 금지 — 3.13 핀).

### Project Structure Notes

- 폴더 트리는 ARCHITECTURE-SPINE.md Structural Seed와 CLAUDE.md 폴더 역할 정의를 그대로 따른다. comparison-ui는 이번엔 자리만.
- shared는 workspace 멤버이자 패키지명 `shared`로 4개 앱이 임포트 예정 — `shared/__init__.py` 등 패키지 구조 필요.

### Testing standards

- 전용 테스트 프레임워크 도입 없음(스파인 미결 사항). AC 검증은 확인 스크립트 + `uv run python -c` 임포트 체크 + README 절차 재현으로 갈음.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.1]
- [Source: _bmad-output/planning-artifacts/architecture/architecture-chatbot_lab-2026-07-05/ARCHITECTURE-SPINE.md#AD-2, AD-7, AD-8, Structural Seed]
- [Source: docs/git-commit-guide.md]

## Dev Agent Record

### Agent Model Used

claude-fable-5

### Debug Log References

- zsh 단어분리 이슈로 챗봇 폴더가 공백 포함 이름으로 생성됨 → 즉시 삭제 후 함수 방식으로 재생성 (해결)
- langgraph는 `__version__` 속성이 없음 → importlib.metadata로 버전 확인 (1.2.7 정상)

### Completion Notes List

- uv workspace: 멤버는 챗봇 4개 폴더. `shared`는 별도 멤버 대신 **루트 패키지(chatbot-lab)가 소유** — 빌드 백엔드 플랫 레이아웃 제약 없이 `import shared.config`(스파인 불변식)를 보장하는 가장 단순한 구조. 스토리 Task 1의 members 목록에서 shared만 제외한 의도적 조정이며 pyproject.toml 주석에 사유 기록.
- Python 3.13.14 (uv 관리) — 시스템 3.14는 미사용. 핀 12종 전부 계획 버전과 일치 설치 확인.
- AC 검증 결과: ①uv sync + 임포트 체크 통과 ②.env.example 존재·.env gitignore 차단 확인 ③check_env 스크립트로 로더 검증(Supabase 키는 Story 1.4까지 공란 허용) ④README 실행 준비 절차 작성.
- .env는 placeholder로 생성됨(OLLAMA_HOST만 유효) — Supabase 값은 Story 1.4에서 입력 예정.

### File List

- pyproject.toml (신규 — 루트 workspace + 버전 핀)
- .python-version (신규)
- uv.lock (신규 — 재현성용 커밋)
- .env.example (신규) / .env (로컬 전용, 미커밋)
- README.md (신규)
- shared/__init__.py, shared/config/{__init__.py, settings.py, check_env.py}
- shared/{schema,db,indexing,eval}/__init__.py, shared/data/.gitkeep
- plain-chatbot/{pyproject.toml, plain_chatbot/__init__.py}
- basic-rag-chatbot/{pyproject.toml, basic_rag_chatbot/__init__.py}
- langchain-rag-chatbot/{pyproject.toml, langchain_rag_chatbot/__init__.py}
- langgraph-rag-chatbot/{pyproject.toml, langgraph_rag_chatbot/__init__.py}
- comparison-ui/.gitkeep

## Change Log

- 2026-07-06: 코드 리뷰(3 레이어) — patch 6건 적용(check_env 실패 경로·마스킹 강화·의존 방향 정리·description 수정·핀 통일·README 경로), defer 2건 기록, status → done.
- 2026-07-06: Story 1.1 구현 완료 — uv workspace·폴더 뼈대·설정 로더·README. 전 AC 검증 통과, status → review.
