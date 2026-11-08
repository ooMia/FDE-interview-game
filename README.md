# FDE Interview

JD 기반의 가상 면접관과 면접을 연습하는 미니 게임 프로젝트.
현재는 React 레이아웃 PoC, FastAPI `/api/health`, 프로필·면접·모델·실험 HTTP 계약이 등록되어 있다. 모델 목록 `GET /api/models`, 상세 `POST /api/models/show`, 구조화 실험 `POST /api/experiments/chat`은 실제 Ollama 요청을 수행한다. 나머지 프로필·면접 API 7개는 `501 not_implemented`를 반환하며, 면접 실행과 웹 연동은 아직 구현되지 않았다.

## 제품과 JD 프로필 모듈

게임 전체의 공통 용어는 [용어집](GLOSSARY.md), 현재 구현·모듈 책임은 [시스템 구조](docs/architecture.md), 미구현 목표는 [제품 계획 초안](docs/product-plan.md)에서 확인한다. 앱에서 재사용할 프로필 자료형·검증 계약은 [`fde-profile`](packages/fde-profile/README.md)이 제공하고, JD별 근거·카탈로그·생성 문서는 [`jd-research` 콘텐츠 작업 공간](content/jd-research/README.md)이 관리한다. 현재 서버는 프로필 자료형을 API 계약에 재사용하지만, JD 콘텐츠의 실제 조회와 면접 실행은 별도 구현 대상이다.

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

접속 주소는 Vite가 출력하는 주소를 따른다. `/api` 개발 프록시를 통해 실험 화면에서 모델 목록·상세·구조화 생성 API를 호출한다. [웹 개발 연결 안내](apps/web/README.md)를 참고한다.

웹 PoC는 1280×680 고정 화면이다. 선호한 B 배치를 기준으로 B1(기준)·B2(질문 확대)·B3(기록 확대)·B4(둘 다 확대)를 하단에서 비교하거나 `/?variant=B2`처럼 직접 연다. 기본값과 이전 `?variant=B` 주소는 B1이다. 준비·면접·결과는 합성 데이터로 배치를 확인하는 화면이며 시계와 평가는 예시다. 실험은 실제 모델 API를 호출하며 입력·실행 상태·최신 결과를 메모리에 보관한다. [구역별 기능 매핑·검증 기록](docs/tasks/2026-11-08-web-layout-poc.md)을 참고한다.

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

## 작업 안내

- [에이전트 진입점](AGENTS.md)
- [작업·검증·인계 절차](docs/workflow.md)
- [작업 기록 템플릿](docs/tasks/TEMPLATE.md)
- [설계 결정 기록](docs/decisions/README.md)
