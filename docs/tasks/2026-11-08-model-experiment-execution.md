# 모델 조회·실험 호출 실행

- 상태: in_progress
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

[PLAN.md](../../PLAN.md)의 1단계 구현 완료. 모델 목록과 상세 조회를 실제 Ollama HTTP 호출에 연결한다. 2단계 실험 호출과 3단계 실기는 아직 진행하지 않았다.

## 근거와 결정

- 기존 httpx, Settings, resolver와 SDK 타입을 재사용한다. 새 의존성·환경변수는 없다.
- 요청별 resolver는 작업 스레드에서 실행하며 요청별 AsyncClient를 닫는다. proxy 환경변수·redirect·자동 재시도는 사용하지 않는다.
- 모델명은 JSON body로 보존한다. 빈 목록은 유효하며 필수 wire 구조와 SDK 필드를 검증한다.
- SDK ShowResponse가 알 수 없는 필드를 버리는 사실을 테스트에서 확인했다. ModelDetail은 이를 상속하고 extra=allow로 확장 메타데이터를 보존한다. 지원 여부를 추정하지 않는다.
- 오류는 안전한 ApiError로 변환하며 upstream 원문은 응답에 노출하지 않는다.
- 계획 조정: 이전 전체 경로 placeholder 테스트에서 이번에 구현한 2개를 즉시 제외했다. 이를 3단계까지 미루면 현재 동작과 테스트가 충돌한다. 나머지 8개는 유지한다.

## 완료 조건

- [x] GET /api/models → /api/tags, POST /api/models/show → /api/show 실행
- [x] 정상·빈 목록·확장 상세·오류 envelope·비정상 HTTP·잘못된 JSON/압축·연결·timeout·호스트 실패 검증
- [x] 매 요청 호스트 재조회, 이벤트 루프 밖 resolver 실행, 클라이언트 정리와 취소 전파 검증
- [x] 실제 오류 OpenAPI 및 잘못된 입력 422 검증

## 작업 순서

1. MockTransport 기반 테스트 작성, gateway 미존재 확인 후 구현.
2. 라우터 테스트 3개가 기존 501로 실패하는 것을 확인하고 실행 연결.
3. 확장 metadata 유실 실패를 확인하고 ModelDetail 보완.
4. 독립 리뷰에서 발견한 압축 해제 오류의 실패 테스트 후 invalid_output 처리.

## 검증 결과

| 디렉토리 | 명령 또는 시나리오 | 결과 |
| --- | --- | --- |
| apps/server | uv run --locked --no-sync pytest -q | 114 passed |
| apps/server | uv run --locked --no-sync pyright | 0 errors |
| apps/server | uv run --locked --no-sync ruff check . | 기존 tests/test_api_contracts.py I001 1건. 작업 전 동일, 새 파일 오류 없음 |
| 루트 | git diff --check | 통과 |
| Windows Ollama 실기 | 목록·상세 조회 | 이번 단계 미실행, MockTransport 결과와 구분 |

## 인계

- 모델 조회 2개만 실행된다. 프로필·면접·실험 8개는 여전히 501이다.
- 다음 행동: PLAN.md 2단계의 실험 호출과 구조화 출력 검증. 생성 timeout 설정도 해당 단계에서 추가한다.
- 커밋·푸시는 수행하지 않았다.
