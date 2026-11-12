# FDE Interview

JD 기반의 가상 면접관과 면접을 연습하는 미니 게임 프로젝트.
현재 웹 준비 화면은 JD 프로필 목록·상세 조회와 복수 선택을 지원한다. FastAPI는 `/api/health`, 프로필 조회 2개, 모델 목록·상세·구조화 실험 3개 API를 구현했다. 실험 화면은 실제 Ollama 요청을 수행하며, 면접 API 5개는 `501 not_implemented`다. 면접·결과 화면의 질문·페르소나·시계·평가는 합성 PoC다.

## 제품과 JD 프로필 모듈

게임 전체의 공통 용어는 [용어집](GLOSSARY.md), 현재 구현·모듈 책임은 [시스템 구조](docs/architecture.md), 미구현 목표는 [제품 계획 초안](docs/product-plan.md)에서 확인한다. 앱에서 재사용할 프로필 자료형·검증 계약은 [`fde-profile`](packages/fde-profile/README.md)이 제공하고, JD별 근거·카탈로그·생성 문서는 [`jd-research` 콘텐츠 작업 공간](content/jd-research/README.md)이 관리한다. 서버는 별도 파일 로더로 카탈로그의 채택 프로필만 읽고 검증한다. 콘텐츠 작성 도구를 import하지 않으며 면접 실행은 후속 구현 대상이다.

## 로컬 준비

필수 도구는 Vite+의 `vp`, Python 프로젝트 관리용 `uv`다. 코드 탐색에는 `trail`을 사용한다.
Python 버전은 `apps/server/.python-version`, 웹 패키지 관리자 버전은 `apps/web/package.json`을 기준으로 한다.
아래 명령은 저장소 루트에서 시작한다.

최초 서버 설정은 [서버 환경 설정](apps/server/README.md#환경-설정)을 먼저 따른다. 기존 `.env`는 덮어쓰지 않는다.

터미널 1 — 서버:

```sh
cd apps/server
uv sync --locked
uv run --locked uvicorn server.main:app --reload --reload-dir src
```

상태 확인: <http://localhost:8000/api/health>, API 문서: <http://localhost:8000/docs>.
현재 `uv run server` 진입점은 미구현 상태이므로 uvicorn 명령을 사용한다.

터미널 2 — 웹:

```sh
cd apps/web
vp install --frozen-lockfile
vp dev
```

접속 주소는 Vite가 출력하는 주소를 따른다. `/api` 개발 프록시를 통해 준비 화면에서 프로필 조회 API를, 실험 화면에서 모델 목록·상세·구조화 생성 API를 호출한다. [웹 개발 연결 안내](apps/web/README.md)를 참고한다.

웹 PoC는 1280×680 고정 화면이다. 선호한 B 배치를 기준으로 B1(기준)·B2(질문 확대)·B3(기록 확대)·B4(둘 다 확대)를 하단에서 비교하거나 `/?variant=B2`처럼 직접 연다. 기본값과 이전 `?variant=B` 주소는 B1이다. 준비 화면은 첫 진입에 실제 JD 목록을 조회하고 선택·상세·지원 자료를 메모리에 보관한다. 미리보기는 첫 선택 JD의 회사·직무만 반영하며 질문·페르소나·시계·평가는 합성 예시다. 실험은 실제 모델 API를 호출하며 입력·실행 상태·최신 결과를 메모리에 보관한다. [구역별 기능 매핑·검증 기록](docs/tasks/2026-11-08-web-layout-poc.md)을 참고한다.

프로필 조회에는 서버의 선택적 `FDE_PROFILE_CONTENT_DIR` 설정이 필요하다. 예제의 `../../content/jd-research`는 `apps/server` 기준으로 해석하며 설정 변경 후 서버를 재시작한다. 미설정·잘못된 콘텐츠는 프로필 API만 503이다. 파일 배치·환경 설정은 [서버 README](apps/server/README.md#환경-설정), 준비 화면 사용·실기 증거는 [웹 README](apps/web/README.md#준비-화면-사용)와 [작업 기록](docs/tasks/2026-11-08-profile-preparation.md)을 따른다. 실제 `.env`는 이번 구현에서 변경하지 않았다.

## 검증

웹 변경 시 `apps/web`에서:

```sh
vp check
vp test
vp run build
```

서버 테스트는 `apps/server`에서:

```sh
uv run --locked pytest -m unit
uv run --locked pytest -m integration
# 전체: uv run --locked pytest
```

[서버 테스트 분류](apps/server/README.md#테스트-분류와-개별-실행)를 따른다. pytest의 테스트 미수집 종료는 검증 성공이 아니다.
실행만 확인할 때는 서버를 시작하고 `/api/health`의 200 응답과 `{"status":"ok"}`를 확인한다.

## 평가 계약

[Evaluation Contract 실행 안내](docs/evaluation.md)에서 모델 없이 실행하는 18개 지표·G0–G3 Gate·합성 회귀 검증과 실제 면접 루프 캡처 방법을 확인한다. 합성 self-test 성공과 실제 면접 메커니즘·사용자 효과 검증을 구분한다.

## 작업 안내

- [에이전트 진입점](AGENTS.md)
- [작업·검증·인계 절차](docs/workflow.md)
- [작업 기록 템플릿](docs/tasks/TEMPLATE.md)
- [설계 결정 기록](docs/decisions/README.md)
