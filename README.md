# FDE Interview

JD 기반의 가상 면접관과 면접을 연습하는 미니 게임 프로젝트.
현재는 React 기본 화면과 FastAPI `/api/health`가 구현되어 있다.

## 제품과 JD 프로필 모듈

게임 전체의 공통 용어는 [용어집](GLOSSARY.md), 현재 구현·모듈 책임은 [시스템 구조](docs/architecture.md), 미구현 목표는 [제품 계획 초안](docs/product-plan.md)에서 확인한다. JD별 근거와 연습용 면접관 페르소나의 데이터·검증 도구는 [`fde-profiles` 모듈](packages/fde-profiles/README.md)이 소유한다. 이 모듈은 아직 서버·웹과 연동되지 않았다.

## 로컬 준비

필수 도구는 Vite+의 `vp`, Python 프로젝트 관리용 `uv`다. 코드 탐색에는 `trail`을 사용한다.
Python 버전은 `apps/server/.python-version`, 웹 패키지 관리자 버전은 `apps/web/package.json`을 기준으로 한다.
아래 명령은 저장소 루트에서 시작한다.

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

접속 주소는 Vite가 출력하는 주소를 따른다. 웹과 API의 연결은 아직 구현되지 않았다.

## 검증

웹 변경 시 `apps/web`에서:

```sh
vp check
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

## 작업 안내

- [에이전트 진입점](AGENTS.md)
- [작업·검증·인계 절차](docs/workflow.md)
- [작업 기록 템플릿](docs/tasks/TEMPLATE.md)
- [설계 결정 기록](docs/decisions/README.md)
