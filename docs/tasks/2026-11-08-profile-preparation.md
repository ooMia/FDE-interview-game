# JD 프로필 조회와 준비 화면 연결

- 상태: done
- 담당: 단계별 구현 에이전트·리뷰 에이전트·Codex 조정자
- 갱신일: 2026-11-08

## 목표와 범위

카탈로그의 JD 목록·상세를 준비 화면에 연결하고 선택 순서·지원 자료·상세를 탭 이동 중 유지한다. 첫 선택 JD의 회사·직무만 기존 면접 PoC에 반영한다. 실제 면접 시작, 질문 생성, 새 JD 생성, 영속 저장은 후속 범위다. 작업별 명세·품질 리뷰와 전체 리뷰가 승인됐다.

## 근거와 결정

[승인 설계](../superpowers/specs/2026-11-08-profile-preparation-design.md), [구조 문서](../architecture.md), [웹 사용 안내](../../apps/web/README.md#준비-화면-사용)를 따른다. 서버의 프로필 조회 두 API를 소비하며 공용 HTTP·JSON 타입은 `apps/web/src/api/client.ts`로 이동했다. 실험의 기존 오류/타입 import는 호환 재노출한다. 서버·프로필 계약·조사 원문은 이 작업에서 변경하지 않았다.

목록 갱신을 새 상세 수명으로 취급해 기존 상세와 진행 중 응답을 폐기한다. 갱신 성공 후 남아 있는 상세 ID는 다시 조회하므로 같은 ID의 `profile_version`이 바뀌어도 이전 내용이 남지 않는다. 자동 재시도·자동 선택은 없다. 지원 자료는 합성 텍스트로만 검증했고 서버에 보내지 않는다.

## 완료 조건

- [x] 실제 목록 조회, 상세·nullable fallback·가상 면책 문구 표시
- [x] B→A 선택·B 해제/재선택 순서, 탭 왕복 보존, 재마운트 초기화
- [x] 목록 loading/empty/503/network failure, 수동 재조회, 입력 보존과 미리보기 잠금
- [x] 목록에서 유실된 ID만 제거, 사라진/역전된 상세 응답 폐기, 상세 404/503 재시도
- [x] 동일 ID의 프로필 버전 갱신 시 상세 재조회
- [x] 첫 선택 JD만 PoC에 반영하고 면접/실험 생성 요청 없음
- [x] 전체 자동 검사, 실제 카탈로그·브라우저 B1–B4·패널 내부 스크롤 검증

## 작업 순서

1. fetch만 대체하는 합성 fixture UI 테스트 8개를 작성해 RED를 확인했다.
2. 공용 HTTP 경계, 준비 API·표시 타입·준비 화면, 첫 진입 마운트와 미리보기 콜백을 구현했다.
3. 실행·설정·구현 경계 문서를 갱신하고 자동 검사·별도 포트 실기를 수행했다.

## 검증 결과

모든 검증은 `feat/jd-profile-preparation`의 격리 작업 트리에서 수행했다. Python 명령에는 `UV_CACHE_DIR=/private/tmp/fde-uv-cache`를 사용했다. 테스트 미수집·생략은 없었다.

<!--prettier-ignore-->
| 디렉토리 | 명령 또는 수동 시나리오 | 결과·증거 |
| --- | --- | --- |
| `apps/web` | `vp install` | exit 0, Already up to date |
| `apps/web` | `vp test src/features/preparation/Preparation.test.tsx` RED | exit 1, 8 failed / 1 file. 실제 JD checkbox와 목록 status 없음, 기존 자동 선택 때문에 미리보기 비활성 단언 실패 |
| `apps/web` | 같은 focused 명령 GREEN | exit 0, 8 passed / 1 file |
| `apps/web` | `vp check` | exit 0, warnings·lint/type errors 0 |
| `apps/web` | `vp test` | exit 0, 29 passed / 3 files; 기존 실험 테스트 그대로 포함 |
| `apps/web` | `vp run build` | exit 0, tsc·Vite build 2/2 successful |
| `apps/server` | `uv run --locked pytest` | exit 0, collected 245 / 245 passed |
| `apps/server` | `uv run --locked pyright` | exit 0, 0 errors·warnings·informations |
| `apps/server` | `uv run --locked ruff check .` | exit 0, All checks passed |
| `content/jd-research` | `uv run --locked tools/profile_docs.py check` | exit 0, 15 profiles·6 companies·12 selected·3 reference-only·683 local links |
| 루트 | `trail build` | exit 0, 55 files / 394 nodes / 922 edges; 로컬 생성 `.ignore`는 제거 |
| 루트 | `git diff --check` | exit 0 |
| 실제 API | 목록·카탈로그 순서·참고 제외·상세 | 프록시 HTTP 200, 목록 12개·catalog 순서 일치; 참고 `wanted-375402`, `wanted-341560`, `wanted-392765` 제외; `wanted-369421` 상세 200 |
| ego-browser | 실제 목록→상세→복수 선택→탭 왕복→PoC | 선택 0개 초기값·미리보기 잠금, 상세 버튼 선택변경 0, `wanted-225016`→`wanted-369421` 큐, `합성 지원 자료` 보존, 첫 JD의 회사·직무만 미리보기 반영 |
| ego-browser | B1–B4·내부 스크롤 | border box 1280×680 유지; 질문 높이 190/230, 기록 폭 288/384. jobs scrollTop 1603.5 / clientHeight 492 / scrollHeight 2095, queue 230.5 / 492 / 723, body scrollTop 0 |
| ego-browser | 생성 호출 경계 | 관측한 resource와 서버 로그에 프로필 GET만 존재, `/api/interviews*`·`/api/experiments/chat` 0회 |

### 실기 환경과 증거 경계

임시 BE는 `127.0.0.1:18081`, 임시 웹은 `127.0.0.1:15181`에서 실행했다. `.env.example`의 모든 FDE 값을 실행 프로세스에 주입하고 `FDE_PROFILE_CONTENT_DIR`만 격리 콘텐츠 절대경로로 덮어썼다. 실제 `.env`를 읽거나 쓰지 않았다. tracked `vite.config.ts`는 유지하고 ignored SDD 임시 config로 검증 포트에 연결했다. 기존 사용자 프로세스는 건드리지 않았고 완료 후 검증 프로세스만 종료했다.

실제 브라우저는 ego-browser TaskSpace 2의 한 페이지에서 확인하고 `finish({keep:[]})`로 종료했다. 개발 React StrictMode의 effect 재실행으로 최초 목록 GET 2개가 관측되며 오류 재시도는 아니다. 합성 fixture 테스트의 첫 진입 조회·수동 재시도 횟수와 구분한다. 모델 설치·Ollama 생성·Windows 설정 변경은 수행하지 않았다. 면접 API 5개의 501 경계는 서버 전체 회귀 검사로 유지했다. 로컬 구현·실기 증거이며 배포 증거는 아니다.

기본 브라우저 viewport 폭 1091은 고정 1280 PoC보다 작아 오른쪽 패널이 잘렸다. 패널의 실제 보이는 위치에 포인터를 놓고 wheel 입력해 스크롤을 확인했으며 fullPage screenshot을 육안 검토했다. 이 고정 폭은 기존 레이아웃 정책이다.

## 인계

- 현재 구현 상태: 준비 화면과 공용 HTTP 이동 구현·검증 완료. `PLAN.md` 3단계에 기록했다.
- 남은 작업 또는 차단 조건: 작업별 명세/품질 리뷰와 전체 리뷰 모두 승인. 미해결 결함 없음. 실제 면접·새 JD 생성·영속 저장은 범위 밖이다.
- 다음 행동: 로컬 feat/jd-profile-preparation 브랜치와 관리형 작업 트리를 보존한다. 실제 면접 실행 등 다음 기능은 별도 계획으로 진행한다.

## 구현 중 확정한 조정

- 상세 응답은 로더에서 검증된 JobProfile을 JSONResponse로 직렬화한다. 기존 중첩 ScoreAnchors의 숫자 별칭이 인스턴스 재검증에서 거부되는 문제를 공유 패키지 변경 없이 회피했다. OpenAPI의 ProfileDetail은 유지하며 응답 JSON의 JobProfile 왕복·0–4 키를 회귀 검사한다. 이 선택이 잘못되면 HTTP 응답 검증 우회가 문제가 될 수 있으므로 로더 검증과 직렬화 회귀가 필수다.
- 동일 ID라도 목록 재조회로 버전이 달라지면 이전 상세와 진행 중 응답을 폐기하고 재조회한다. 이 선택의 비용은 상세 GET 한 번이며 오래된 상세를 최신 요약과 함께 표시하는 일을 방지한다.

## 최종 인수·리뷰

- 작업별 세 리뷰 모두 명세 준수·품질 승인. 전체 브랜치 리뷰 범위 `0bc7b62..ffb8bac`는 Ready to merge: Yes, Critical/Important/Minor 없음이었다.
- 전체 리뷰는 구현 조정 두 건도 검토했다. 실제 면접 실행·JD 생성·영속 저장 및 반응형 전환은 승인된 제외 범위임을 확인했다. 배포 판정은 수행하지 않았다.
- 조정자가 같은 제품 코드에서 독립 재실행: 서버 245 passed (3.82s), Pyright 0, Ruff 통과; 웹 29 passed (1.90s), vp check 경고/오류 없음, build 2/2 통과. 이후 변경은 완료 상태를 기록하는 문서뿐이다.
- 각 단계에서 같은 작업이 3회 연속 실패한 경우는 없었다. 사용량 한도 중단 후 같은 구현자·모델로 재개했으며 실패에 따른 모델 격상은 없었다. 최종 전체 리뷰 모델은 시작 시 역할별로 미리 지정했다.
- 원본 체크아웃과 사용자 apps/web/.ignore, 실제 .env·Windows 설정·JD 원문/생성 Markdown은 보존했다. merge·push·publish는 수행하지 않았다.
- 실행용 상세 보고서와 임시 실기 파일은 계획 전용 SDD scratch에 두었고, 검증 요약·조정·커밋 이력은 이 문서와 Git에 남긴 뒤 해당 scratch만 정리한다. 관리형 Git 작업 트리는 제거하지 않는다.
