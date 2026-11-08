# P0・P1 모듈 경계 정리

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

참조 대화 `FDE 프로젝트 정리`의 권장 실행 순서: Gateway의 API 역방향 의존성 제거(P0), JD 문서 도구 책임 분리(P1), 모델 API 오류 처리 통합(P1). 외부 동작과 데이터·생성물은 유지한다.

## 근거와 결정

미커밋 모델 조회 구현을 먼저 별도 선행 커밋으로 보존했다. 이후 세 리팩터링을 각각 커밋한다. 편집기 설정·py.typed·gitignore 변경은 작업 범위 밖으로 보존한다. 새 외부 의존성은 추가하지 않는다.

## 완료 조건

- [x] P0: 모델 공통 타입을 ollama_types가 소유하고 API는 재노출한다. Gateway는 API 계층을 import하지 않는다.
- [x] P1: 문서 도구의 CLI·I/O·렌더링·검증 분리, 15개 프로필과 생성물 불변
- [x] P1: 공통 FastAPI 예외 핸들러, HTTP 응답·OpenAPI 불변

## 검증 결과

- 시작 기준선: 서버 pytest 114개, Pyright 0 오류; JD pytest 68개 및 check 통과.
- P0: 서버 pytest 114개, Pyright 0 오류. 기존 테스트로 동작 불변 검증.

## 인계

각 변경의 검증 후 순차 커밋한다. P2 및 웹 리팩터링은 범위 밖이다.

- P1 문서 도구: pytest 68개 통과. schema/render/check 성공, 32개 생성·원본 파일 SHA-256 불변 확인. CLI 경로와 출력·오류 처리는 유지했다.

- P1 오류 처리: 모델 라우터의 반복 try/except를 앱 예외 핸들러로 통합했다. 의존성 조립 시 발생한 OllamaCallError도 같은 계약으로 처리한다. 새 14개 오류 테스트가 통합 전 실패하고 통합 후 통과했다.
- 최종 서버 pytest 128개, Pyright 0 오류, 변경 서버 파일 Ruff 통과. OpenAPI 전체 JSON이 변경 전과 동일하다. 기존 tests/test_api_contracts.py의 Ruff I001은 이번 범위 밖으로 유지했다.
- 실제 Windows 연결은 수행하지 않았다. 이번 작업은 MockTransport 기반 동작 불변 리팩터링이며 원격 서비스 검증과 구분한다.
