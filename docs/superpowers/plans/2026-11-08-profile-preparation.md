# JD Profile API and Preparation Screen Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 초기 MVP JD를 API에서 조회하고 준비 화면에서 상세·선택 순서·지원 자료를 관리한다.

**Architecture:** 서버의 파일 로더가 기존 카탈로그·JobProfile을 검증하고 기존 두 프로필 라우트에 연결한다. 웹은 공통 fetch 경계를 재사용하고 준비 화면만 기능 단위로 분리한다. DB·자동 생성·실제 면접 실행을 추가하지 않는다.

**Tech Stack:** Python 3.12+, FastAPI, Pydantic, jsonschema, referencing, React, TypeScript, Vite+, 기존 React Testing Library/jsdom.

**Spec:** [설계와 수용 조건](../specs/2026-11-08-profile-preparation-design.md). 사용자의 단계별 구현 요청으로 승인됨.

## Global Constraints

- Python 3.12 이상, 기존 FastAPI·Pydantic·jsonschema·referencing 및 React·TypeScript·Vite+를 사용하며 새 런타임 의존성은 추가하지 않는다.
- 서버는 `content/jd-research`의 작성 도구를 import하거나 패키지로 설치하지 않는다. `JobProfile` 계약과 별도 파일 로딩 경계를 사용한다.
- 초기 선택 목록은 `catalog/initial-mvp.json`의 `companies` 순서와 각 `profile_ids` 순서를 따른다. 참고·제외 프로필과 폴더의 다른 JSON을 자동 등록하지 않는다.
- 실제 `.env`·Windows 설정·JD 원본 JSON·생성 Markdown을 수정하지 않는다. 예제·테스트·작업 기록의 지원 자료는 합성 데이터만 사용한다.
- 기존 실험 API·화면과 B1–B4 배치를 유지한다. 면접 5개 API는 501 상태로 남기고 미리보기에서 호출하지 않는다.
- 실행은 `superpowers:subagent-driven-development`로 진행한다. 구현자는 작업별로 순차 투입하고 각 작업의 명세·품질 리뷰 후 전체 리뷰를 수행한다.
- 같은 작업의 실제 수정·검증이 3회 연속 실패하면 모델 격상 없이 중단하고 원인·시도·남은 변경을 사용자에게 보고한다. 의도된 RED 테스트는 실패 횟수에서 제외한다. 재개 지시 전에는 다음 작업으로 진행하지 않는다.

## Review Focus

1. 잘못된 카탈로그·채택 파일 하나의 누락을 빈/부분 성공 목록으로 숨기지 않는다 → Task 1.
2. 참고·제외 ID와 경로 이탈 입력으로 미채택 파일을 읽지 않는다 → Task 1–2.
3. 새 설정 미지정이나 다른 cwd가 기존 실험 기능·health를 깨뜨리지 않는다 → Task 1–2.
4. 목록 갱신·상세 응답 역전이 선택 순서·지원 자료·현재 상세를 오염시키지 않는다 → Task 3.
5. nullable 출처 사실과 면접 미구현 상태를 UI가 실제 정보·세션으로 꾸미지 않는다 → Task 2–3.

---

## 파일 책임과 실행 순서

Task 1은 콘텐츠 읽기·검증과 설정, Task 2는 HTTP 변환·오류, Task 3은 준비 UI·공통 fetch 소비와 실행 문서를 소유한다. 기존 `fde-profile`·콘텐츠 작성 도구의 구현은 변경하지 않는다. 각 작업을 커밋·리뷰한 뒤 다음 작업을 시작하며 전체 리뷰는 마지막에 한 번 수행한다. 커밋은 로컬 작업 브랜치에만 만들고 merge·push·publish는 별도 요청을 따른다.

실행 시작 시 `using-git-worktrees`로 작업 공간을 격리하고 이 계획 전용 SDD ledger를 만든다. 기존 미추적 `apps/web/.ignore`는 사용자 변경으로 보존한다. 작업 brief에는 해당 Task와 Global Constraints를 전달하고 전체 대화 기록은 상속하지 않는다. 계획 승인과 spec 승인 여부를 ledger에 기록한다.

### Task 1: 카탈로그 파일 로더와 콘텐츠 설정

**Files:**

- Create: `apps/server/src/server/profile_catalog.py` — HTTP와 무관한 파일 로딩·검증·안전한 도메인 오류.
- Modify: `apps/server/src/server/settings.py`, `apps/server/.env.example`, `apps/server/README.md` — 선택적 경로와 적용 안내.
- Test: `apps/server/tests/test_profile_catalog.py`, `apps/server/tests/test_settings.py`.
- Modify: `apps/server/tests/conftest.py` — 합성 콘텐츠 fixture.

**Interfaces:**

- Consumes: `fde_profile.JobProfile.model_validate_json(json_data)` 및 기존 카탈로그 Schema.
- Produces: `load_profiles(content_dir: Path) -> list[JobProfile]`, `ProfileCatalogError(Exception)` in `server.profile_catalog`.
- Produces: `Settings.profile_content_dir: NonEmpty | None = None`. 상대 경로 해석은 Task 2의 소비자가 담당한다.
- Test fixture: `profile_tree(tmp_path: Path) -> Path`. 기존 Schema를 복사하고 완전히 합성인 유효 JobProfile JSON으로 `sample-b`, `sample-a`, `reference-only`를 만든다. 카탈로그는 이 순서의 채택 2개, reference-only 참고 1개, 파일 없는 excluded-only 제외 1개를 가진다. 실제 JD 내용은 fixture에 복사하지 않는다.

- [x] **Step 1: `profile_tree`와 로더 실패 테스트 작성.** 정상 순서·비채택 제외의 핵심 단언:

```python
def test_loads_only_selected_profiles_in_catalog_order(profile_tree: Path) -> None:
    profiles = load_profiles(profile_tree)
    assert [p.profile_id for p in profiles] == ["sample-b", "sample-a"]
```

추가 테스트: `test_empty_selection_is_valid`, `test_missing_or_invalid_catalog_fails`, `test_one_invalid_selected_profile_rejects_entire_catalog`, `test_duplicate_or_overlapping_selection_fails`, `test_id_filename_mismatch_fails`, `test_unsafe_id_and_escaping_symlink_fail`.
각각 빈 채택→`[]`; 카탈로그/Schema/채택 파일 누락·JSON/JobProfile 오류·중복 ID·참고/제외 중첩·ready/선정 불일치·`../outside`·루트 밖 symlink→`ProfileCatalogError`를 단언한다. 누락한 제외 파일은 정상 로드에 영향을 주지 않아야 한다.

- [x] **Step 2: RED 확인.** `cd apps/server && uv run --locked pytest tests/test_profile_catalog.py -q`. 미구현 로더로 실패함을 확인한다.
- [x] **Step 3: 로더와 설정 구현.** 기존 Schema로 카탈로그 검증(원격 참조 차단) 후 채택 ID만 순서대로 읽는다. ID slug·resolve 경로 경계·전역 중복/참고/제외 중첩·본문 ID를 검사한다. 반환 전 전체 검증을 마치며 파일 I/O·JSON·스키마·모델 오류만 `ProfileCatalogError`로 변환한다. 프로그래밍 오류를 포괄 catch하지 않는다.
- [x] **Step 4: 설정 동작 테스트 추가·통과 확인.** `FDE_PROFILE_CONTENT_DIR` 미설정은 None, 빈 값/공백은 ValidationError, 환경변수는 예제보다 우선함을 `test_settings.py`에서 단언한다. 예제에는 `../../content/jd-research`, apps/server 기준 상대 경로, 필수 파일, 미설정 시 프로필만 503, 재시작 필요를 주석으로 남긴다. 예제 상단의 “모두 필수” 설명에도 이 선택적 항목의 예외를 반영한다. 실제 `.env`는 읽거나 수정하지 않는다.
- [x] **Step 5: GREEN 및 회귀 확인.** `apps/server`에서 `uv run --locked pytest`, `uv run --locked pyright`, `uv run --locked ruff check .`. 모두 exit 0, pytest 수집 0건·skip으로 핵심 검증을 대체하지 않는다.
- [x] **Step 6: 해당 작업 파일만 커밋.** `feat(server): load selected JD profiles from catalog`. 보고서에 RED/GREEN 명령·결과·설정 미적용 경계를 남긴다.

### Task 2: 프로필 목록·상세 API를 실행한다

**Files:**

- Modify: `apps/server/src/server/api/profiles.py` — 동기 dependency/GET 라우트.
- Modify: `apps/server/src/server/api/contracts.py`, `apps/server/src/server/main.py` — nullable 요약·오류 코드·중앙 예외 처리.
- Test: `apps/server/tests/test_profile_routes.py` (신규), `apps/server/tests/test_api_routes.py`.
- Modify: `apps/server/README.md` — 실제 경로·오류·미구현 5개 안내.

**Interfaces:**

- Consumes: Task 1의 `load_profiles(content_dir: Path) -> list[JobProfile]`, `ProfileCatalogError`, `Settings.profile_content_dir`.
- Produces: `get_profiles() -> list[JobProfile]` in `server.api.profiles`; 경로 설정을 apps/server 기준으로 resolve해 로더를 호출한다. 미설정은 `ProfileCatalogError`.
- Produces: `list_profiles(profiles: Annotated[list[JobProfile], Depends(get_profiles)]) -> list[ProfileSummary]`, `get_profile(profile_id: Identifier, profiles: Annotated[list[JobProfile], Depends(get_profiles)]) -> JSONResponse`.
- Wire: GET `/api/profiles`→요약 배열, GET `/api/profiles/{profile_id}`→기존 JobProfile. 요약 company/title을 `str | None`으로 확장하고 다른 필드·상세 계약은 유지한다.
- Errors: 404 `not_found` / `Profile was not found.`; 503 `profile_unavailable` / `Profile catalog is unavailable.`. 양쪽 `request_id=null`, `retryable=false`. 코드 추가는 HTTP `ApiError`에만 반영한다.

Task 2 실행 보정: 상세는 검증된 JobProfile을 JSONResponse로 직렬화하며 response_model=ProfileDetail 선언은 유지한다. 기존 중첩 숫자 별칭 재검증 문제를 패키지 변경 없이 회피한다. 응답을 JobProfile.model_validate_json으로 왕복 검증하고 anchors의 0–4 별칭을 테스트한다.

- [x] **Step 1: 합성 파일을 실제로 읽는 HTTP 테스트 작성.** `profile_tree`와 환경변수를 사용하고 socket connect를 금지한다. `test_lists_and_returns_selected_profile`은 GET 목록 200 및 ID 순서 `["sample-b", "sample-a"]`, 상세 200·ID/version·`persona.fictional=true`를 단언한다. `test_unknown_reference_and_excluded_profiles_return_404`는 `missing`, `reference-only`, `excluded-only` 모두 404·안전한 ApiError임을 단언한다.
- [x] **Step 2: RED 확인.** `cd apps/server && uv run --locked pytest tests/test_profile_routes.py -q`. 기존 501 응답과 기대 200/404의 불일치를 확인한다.
- [x] **Step 3: dependency·라우트·예외 변환 구현.** sync 함수로 파일 작업을 worker thread에서 실행한다. 상세는 검증된 목록에서 ID를 찾아 반환하며 요청 ID로 파일 경로를 만들지 않는다. `main.py`에 ProfileCatalogError→503 중앙 handler 하나를 등록한다. 새 오류에 Ollama 타입/게이트웨이를 의존시키지 않는다.
- [x] **Step 4: 경계·OpenAPI 테스트 추가.** `test_unconfigured_catalog_does_not_break_health_or_experiments`는 설정 미지정 상태의 프로필 503·health 200·기존 gateway override 실험 200을 검증한다. `test_catalog_failure_is_safe_503`은 누락/파손 파일의 예외·로컬 경로가 응답에 없음을 단언한다. `test_relative_content_path_is_independent_of_cwd`는 chdir 후에도 동일 결과, `test_summary_preserves_null_facts`는 company/title null을 확인한다. `test_profile_openapi`는 목록 200/503, 상세 200/404/503 및 501 제거를 확인한다. 기존 placeholder CASES에는 면접 5개만 남긴다.
- [x] **Step 5: GREEN 및 회귀 확인.** Task 1과 같은 서버 전체 pytest·Pyright·Ruff 명령을 통과한다. 프로필 2개·모델/실험 3개가 구현되고 면접 5개만 501임을 README에 반영한다.
- [x] **Step 6: 해당 작업 파일만 커밋.** `feat(server): serve selected JD profile APIs`.

### Task 3: 준비 화면을 연결하고 실행 검증을 기록한다

**Files:**

- Create: `apps/web/src/api/client.ts` — 기존 공통 fetch·ApiRequestError 이동.
- Modify: `apps/web/src/features/experiment/api.ts`, `apps/web/src/features/experiment/types.ts` — 공통 클라이언트 소비·기존 공개 import 호환 재노출.
- Create: `apps/web/src/features/preparation/{api.ts,types.ts,Preparation.tsx,Preparation.test.tsx}` — 프로필 호출·사용 필드 타입·준비 화면·소비자 테스트.
- Modify: `apps/web/src/InterviewPrototype.tsx`, `apps/web/src/App.css` — 첫 진입 마운트·미리보기 콜백·내부 스크롤.
- Modify: `apps/web/README.md`, `README.md`, `docs/architecture.md`, `apps/web/AGENTS.md`, `PLAN.md` — 구현 상태·설정·실행 경계.
- Create: `docs/tasks/2026-11-08-profile-preparation.md` — 검증·인계 기록.

**Interfaces:**

- Consumes: Task 2의 두 GET API. source.url은 nullable, source.accessed_on은 ISO 날짜 문자열. 상세는 API 정본의 전체 JobProfile이며 웹 타입은 표시하는 필드만 선언한다.
- Produces: 공용 JSON 타입 `JsonValue`·`JsonObject`, `request<T>(path: string, body?: unknown): Promise<T>`와 기존 `ApiRequestError` in `src/api/client.ts`; `/api` 접두어·오류·재시도 없음 동작을 그대로 옮긴다. 공용 클라이언트는 기능 폴더를 import하지 않으며 experiment/types.ts는 JSON 타입을 호환 재노출한다.
- Produces: `profileApi.list(): Promise<ProfileSummary[]>`, `profileApi.detail(profileId: string): Promise<ProfileDetail>` in preparation/api.ts. 상세 ID는 `encodeURIComponent`로 경로에 넣는다.
- Produces: `Preparation({ active, onPreview }: { active: boolean; onPreview: (profile: ProfileSummary) => void })`. 첫 준비 탭 진입 시 마운트하고 이후 숨겨 상태를 유지한다. 부모는 onPreview의 첫 선택 요약으로 PoC 회사/직무 표시만 바꾼다.

- [x] **Step 1: 준비 화면 소비자 테스트 작성.** 기존 방식대로 `// @vitest-environment jsdom`·React Testing Library·`vite-plus/test`를 사용하고 fetch만 대체한다. 파일 안의 합성 ProfileSummary/상세 fixture로 테스트한다. `test_selects_in_click_order_and_preserves_materials_across_navigation`은 B→A 체크 후 큐 `[B,A]`, B 해제·재체크 후 `[A,B]`, 지원 자료 `합성 지원 자료`와 탭 왕복 보존을 단언한다.
- [x] **Step 2: RED 확인.** `cd apps/web && vp test src/features/preparation/Preparation.test.tsx`. 기존 합성 JD 화면으로 필요한 상태·API 동작이 없어 실패함을 확인한다.
- [x] **Step 3: 공통 HTTP 경계와 준비 UI 구현.** 기존 세 패널 유지, 첫 진입 목록 조회·수동 재조회·자동 선택 없음. 카드 상세 버튼/선택 시 상세 조회, 진행 순서 패널에 설계의 상세 필드와 재시도 표시. ID 기반 큐·controlled 지원 자료·요청 수명별 stale 응답 폐기. 갱신 중/실패 시 선택·미리보기 잠금, 성공 시 유실 ID만 제거. 새 JD 입력은 생성 미구현 상태로 비활성화한다. 회사/직무 null은 `회사 미기재`/`직무명 미기재`, 출처 null은 `출처 URL 미기재`로 표시한다. 미리보기 옆에는 `JD만 반영한 PoC · 질문·페르소나·시계는 합성 예시`를 표시한다.
- [x] **Step 4: 실패·경계 테스트 추가.** 아래 각각에 고유한 시나리오와 단언을 둔다.
  - `test_list_loading_empty_failure_and_manual_retry`: 로딩/빈 목록/503·네트워크 실패 표시, 자동 선택/자동 재시도 없음, 실패 시 입력 유지.
  - `test_refreshed_list_prunes_only_missing_ids`: `[B,A]` 중 B만 사라지면 `[A]`, 지원 자료 보존, 사라진 상세와 뒤늦은 응답 폐기.
  - `test_stale_detail_and_detail_failure_do_not_change_queue`: A/B 상세 응답 역전 시 B만 표시; 상세 404/503·수동 재시도는 큐를 바꾸지 않음.
  - `test_null_facts_and_fictional_disclaimer_are_visible`: nullable 사실 fallback 문구·가상 면접관 면책 문구·출처 링크 표시.
  - `test_preview_uses_first_selection_without_starting_an_interview`: 0개/목록 로딩·실패 시 비활성, 선택 첫 항목의 회사/직무와 합성 표시, `/api/interviews`·`/api/experiments/chat` 호출 0회.
  - `test_remount_resets_local_inputs`: 언마운트·새 마운트 후 선택 없음·지원 자료 비어 있음.
    기존 experiment/api.test.ts·Experiment.test.ts가 공통 fetch 이동 후에도 그대로 통과해야 한다.
- [x] **Step 5: 실행·검증 문서 갱신 및 전체 검사.** 신규 설정·준비 API·PoC 경계·읽기 전용 파일 배치와 아래 명령의 결과를 작업 기록에 남긴다. 과거 작업 기록은 수정하지 않는다.

```sh
# apps/server
uv run --locked pytest
uv run --locked pyright
uv run --locked ruff check .
# apps/web
vp check
vp test
vp run build
# content/jd-research (자료 읽기 전용 무결성 검사)
uv run --locked tools/profile_docs.py check
# repository root
git diff --check
```

모든 명령 exit 0, 테스트 미수집은 실패로 취급한다. 실제 `.env`를 변경하지 않고 실행 프로세스에만 `FDE_PROFILE_CONTENT_DIR`를 주입해 실제 카탈로그 목록 12개·참고 3개 제외·선택 ID 상세를 확인한다. 브라우저에서 실제 API 기반 목록→상세→복수 선택→탭 왕복→PoC 미리보기와 B1–B4·내부 스크롤을 확인한다. 자료를 새로 조사하거나 Ollama 생성을 재실행할 필요는 없다. 구동 중 사용자의 서버를 종료·재시작하지 않고 필요 시 별도 포트의 검증 서버/프록시를 사용한다.

- [x] **Step 6: 해당 작업 파일만 커밋.** `feat(web): connect JD profile preparation screen`. 작업별 리뷰 후 전체 BASE..HEAD 리뷰를 한 번 수행하고 Critical/Important 미해결이 없을 때만 완료로 보고한다. 실패 상한에 도달하면 Global Constraints에 따라 중단한다.

## 계획 자체 점검

- Spec 요구를 Task 1(파일/설정), Task 2(HTTP), Task 3(화면·실기·문서)에 대응시켰다.
- 세 작업의 함수·타입은 Interfaces에 정의했으며 미래 면접 세션 API 구현은 포함하지 않았다.
- Review Focus 5개를 각 작업의 명시적 테스트와 연결했다. 구현 본문은 작성하지 않았다.
- 현재 저장소 탐색만 수행했고 제품 코드 변경·테스트 실행·새 의존성 설치는 하지 않았다. 기존 21/193개 테스트 수치는 과거 기준선이며 실행 시 다시 검증한다.
