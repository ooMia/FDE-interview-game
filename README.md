# FDE Interview

JD 기반의 가상 면접관과 면접을 연습하는 미니 게임 프로젝트.
로컬 면접 연습실은 제공된 JD와 이력서로 면접을 진행하고, 본인의 회고와 근거 기반 평가를 저장한다. 저장소 루트에서 다음 명령을 실행한 뒤 [연습실](http://127.0.0.1:4173)을 연다.

```sh
npm --prefix apps/interview run dev
```

실행 환경과 기록 이전·복구 방법은 [연습실 사용 안내](apps/interview/README.md)를 따른다.

## 제품과 JD 프로필 모듈

게임 전체의 공통 용어는 [용어집](GLOSSARY.md), 현재 구현·모듈 책임은 [시스템 구조](docs/architecture.md), 미구현 목표는 [제품 계획 초안](docs/product-plan.md)에서 확인한다. 앱에서 재사용할 프로필 자료형·검증 계약은 [`fde-profile`](packages/fde-profile/README.md)이 제공하고, JD별 근거·카탈로그·생성 문서는 [`jd-research` 콘텐츠 작업 공간](content/jd-research/README.md)이 관리한다. 서버는 별도 파일 로더로 카탈로그를 검증한다. 연습실은 채택·참고 프로필 15개를 제공한다.

## 로컬 준비

필수 도구는 Vite+의 `vp`, Python 프로젝트 관리용 `uv`다. 코드 탐색에는 `trail`을 사용한다.
Python 버전은 `apps/server/.python-version`, 프런트엔드 도구 버전은 `apps/interview/package.json`과 잠금 파일을 따른다. 처음 사용할 때 [서버 환경 설정](apps/server/README.md#환경-설정)을 적용하고 저장소 루트에서 의존성을 설치한다.

```sh
(cd apps/server && uv sync --locked)
(cd apps/interview && vp install --frozen-lockfile)
```

기존 practice·web 개발 서버를 종료한 뒤 위의 연습실 실행 명령을 사용한다. 실행기는 React를 빌드하고 FastAPI가 화면과 상대 경로 `/api`를 같은 주소에서 제공한다. 레이아웃 예시는 [레이아웃 실험](http://127.0.0.1:4173/?lab=layout)에서 연다.

## 검증

웹 변경 시 `apps/interview`에서 실행한다.

```sh
vp check
vp test
vp run build
npm run test:practice
npm run test:runner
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
