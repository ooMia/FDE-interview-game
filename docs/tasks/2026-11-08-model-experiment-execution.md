# 모델 조회·실험 호출 실행

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

[PLAN.md](../../PLAN.md)의 모델 조회·실험 호출 구현과 3단계 회귀 검사·실기 확인을 기록한다. 자동 회귀 검사와 Windows 실기를 완료했다. 구현 완료·실기 성공·초기 timeout을 구분해 기록한다.

## 근거와 결정

- 기존 httpx, Settings, resolver와 SDK 타입을 재사용한다. 1단계에는 새 의존성·환경변수가 없다.
- 요청별 resolver는 작업 스레드에서 실행하며 요청별 AsyncClient를 닫는다. proxy 환경변수·redirect·자동 재시도는 사용하지 않는다.
- 모델명은 JSON body로 보존한다. 빈 목록은 유효하며 필수 wire 구조와 SDK 필드를 검증한다.
- SDK ShowResponse가 알 수 없는 필드를 버리는 사실을 테스트에서 확인했다. ModelDetail은 이를 상속하고 extra=allow로 확장 메타데이터를 보존한다. 지원 여부를 추정하지 않는다.
- 오류는 안전한 ApiError로 변환하며 upstream 원문은 응답에 노출하지 않는다.
- 1단계 계획 조정: 이전 전체 경로 placeholder 테스트에서 당시 구현한 2개를 즉시 제외했다. 이를 3단계까지 미루면 현재 동작과 테스트가 충돌한다. 나머지 8개는 유지한다.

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

## 1단계 검증 결과 (당시)

<!--prettier-ignore-->
| 디렉토리 | 명령 또는 시나리오 | 결과 |
| --- | --- | --- |
| apps/server | uv run --locked --no-sync pytest -q | 114 passed |
| apps/server | uv run --locked --no-sync pyright | 0 errors |
| apps/server | uv run --locked --no-sync ruff check . | 기존 tests/test_api_contracts.py I001 1건. 작업 전 동일, 새 파일 오류 없음 |
| 루트 | git diff --check | 통과 |
| Windows Ollama 실기 | 목록·상세 조회 | 이번 단계 미실행, MockTransport 결과와 구분 |

## 인계

- 모델 조회·실험 3개가 실행된다. 프로필·면접 7개는 여전히 501이다.
- 다음 행동: 웹 연결 또는 면접 기능은 별도 계획으로 진행한다. 현재 3개 API는 자동·실기 검증 완료이며 초기 호출 지연은 아래 관측과 설정 주석을 참고한다.
- 2단계 변경은 커밋·푸시하지 않았다.

## 2단계 실행 기록

- 2단계 종료 당시 상태: 구현 완료, 3단계 실기 전이므로 전체 작업은 in_progress였다.
- 기존 작업 트리의 ollama_types.py 빈 줄 변경은 보존했다. 작업 브랜치 `feat/experiment-chat-api`.
- 실패 확인: 새 라우트 테스트 23개가 기존 501로 실패한 후 실행을 연결했다.
- Ruling: 실험 타입은 ollama_types 소유, api/contracts는 재노출 — P0 역의존 제거를 유지한다. 공개 HTTP 필드는 같다.
- Ruling: parse_experiment_response는 검증 전 dict[str, object]를 받아 유한 JSON으로 검증한다 — 미검증 wire를 이미 JsonValue인 것으로 가정하지 않는다.
- Ruling: 직접 사용하는 referencing도 명시 의존성으로 선언한다 — 암묵적 전이 의존성을 피한다.
- Ruling: 구현한 실험 경로는 placeholder 테스트에서 즉시 제외한다 — 3단계까지 미루면 회귀 검사가 현재 동작과 충돌한다.
- Draft 2020-12의 실제 subschema와 참조 대상만 순회한다. annotations의 일반 JSON은 스키마로 오인하지 않는다.
- 참조를 통해 annotation 객체가 스키마가 되는 경로의 외부 ref가 502로 늦게 실패하는 테스트를 확인하고, 참조 대상도 송신 전에 검사해 422로 수정했다.
- decode가 이벤트 루프에서 실행되는 실패 테스트 확인 후 작업 스레드로 옮겼다. 전체 deadline은 스키마 검사·resolver·HTTP·decode·응답 검증을 포함한다.
- 유한 JSON·완료 envelope·assistant·metrics·출력 스키마를 검증한다. raw_response는 SDK 기본값을 더하지 않고 깊은 사본을 만든다.
- 사고 숨김은 raw_response의 모든 thinking 키에 적용한다. value/content에 사고를 합치지 않는다.
- request_id는 상관관계용, 이력은 호출자 소유다. 자동 재시도·모델 설치·서버 이력 저장은 없다.
- timeout/취소가 실행 중인 작업 스레드나 원격 GPU 계산을 중단한다고 보장하지 않는다.
- 실제 Windows 연결·생성은 이번 단계에서 실행하지 않았다.

### 2단계 최종 검증

<!--prettier-ignore-->
| 디렉토리 | 명령·시나리오 | 결과 |
| --- | --- | --- |
| apps/server | uv run --locked --no-sync pytest -q | 193 passed |
| apps/server | uv run --locked --no-sync pyright | 0 errors, 0 warnings |
| apps/server | uv run --locked --no-sync ruff check src tests/test_experiment_routes.py tests/test_experiment_gateway.py tests/test_settings.py tests/test_api_routes.py | 통과 |
| apps/server | uv run --locked --no-sync ruff check . | 기존 I001 2건: tests/test_api_contracts.py, tests/test_ollama_gateway.py. HEAD 원본을 stdin으로 검사해 동일 실패 확인. 변경 파일 새 오류 없음 |
| 루트 | git diff --check | 통과 |
| 독립 리뷰 | 참조·JSON·사고·오류·deadline·취소 | 중대한 결함 없음. 내부 $id/상대/URN 참조도 허용하도록 실패 테스트 후 보완 |
| Windows Ollama | 실제 추론 | 미실행, 3단계에서 확인 |

- 내부 참조는 fragment와 문서 안의 내장 $id 리소스를 모두 허용한다. 조회 불가능한 참조는 422이며 registry는 네트워크 retrieval을 하지 않는다.
- 새 필수 환경변수 주석과 실행 예시는 서버 .env.example·README에 반영했다. 실제 사용자 .env는 수정하지 않았다.
- 2단계 새 테스트는 전송 보존·이력 격리·사고 on/off·raw 사본·유한 JSON·내부/외부 참조·upstream 오류·전체/HTTP timeout·정리·취소를 검증한다.

## 3단계 회귀 검사와 실기 확인

- 검증일: 2026-11-08 (KST).
- 현재 상태: 자동 회귀 검사·모델 조회·구조화 생성·사고 표시 제어 실기 확인 완료.
- 테스트는 `.env.example` fixture를 사용하고 개발자 `.env`를 읽지 않는다. 실기는 서버 전용 실제 설정을 사용한다. 루트 자격증명 `.env`는 읽지 않는다.
- 2단계 당시의 Ruff I001 2건은 이후 커밋 `a3d76b2`에서 정리되었다. 3단계 시작 시 현재 작업 트리의 전체 Ruff 검사는 통과했다. 과거 검사 결과를 현재 상태로 덮어쓰지 않는다.

### 자동 회귀 검사

<!--prettier-ignore-->
| 요구사항 | 현재 증거 |
| --- | --- |
| 미구현 프로필·면접 7개만 501, 기본 입력 422 유지 | test_api_routes.py의 CASES 7개와 입력 검증 테스트 |
| 구현 3개 API 성공·실패 및 OpenAPI | test_model_routes.py, test_experiment_routes.py |
| 빈 모델 목록·모델명·확장 메타데이터 보존 | test_ollama_gateway.py |
| 요청별 이력 격리·think 생략/false/문자열·표시 on/off | test_chat_preserves_request_and_filters_thinking |
| 완료 상태·잘못된 JSON·NaN/Infinity·출력 스키마 검증 | test_invalid_output_is_safe_and_correlated, test_nonfinite_json_is_invalid_even_without_schema_constraints |
| 잘못된 스키마·외부 참조 송신 전 차단·내부 참조 허용 | test_invalid_schema_is_422_without_http, test_internal_ref_is_allowed, test_embedded_resource_refs_are_local |
| 읽기 timeout·HTTP 200 오류 envelope | test_chat_transport_failures, test_chat_upstream_failures |
| 전체 deadline·취소·성공/실패 후 클라이언트 정리 | test_deadline_and_client_cleanup 및 모델 gateway의 정리 테스트 |
| 생성 timeout 필수·유한 양수·환경변수 우선 | test_settings.py, conftest.py의 example_server_environment |

<!--prettier-ignore-->
| 디렉토리 | 실행 명령 | 결과 |
| --- | --- | --- |
| apps/server | uv run --locked pytest -q | 193 passed |
| apps/server | uv run --locked pyright | 0 errors, 0 warnings |
| apps/server | uv run --locked ruff check . | All checks passed |
| 루트 | git diff --check | 통과 |

### 실기 환경과 경계

- Mac의 FastAPI 앱을 HTTP 클라이언트(httpx ASGITransport)로 호출했다. 앱 dependency override와 Ollama mock transport는 사용하지 않았다. 서버→Windows는 실제 HTTP·mDNS 통신이다. 브라우저 UI·웹 연결 및 Uvicorn TCP 수신은 이번 검증 범위가 아니다.
- 샌드박스 내 첫 probe는 discovery_permission_denied로 HTTP 미시도였다. 네트워크 권한을 확장해 동일 probe를 실행한 뒤 mDNS 조회와 모든 진단 endpoint가 성공했다. Windows 장애로 분류하지 않았다.
- 실제 resolver 선택: sean.local → http://192.168.0.105:11434. 관측 Ollama 버전 0.34.3. probe의 /api/version, /api/tags, /api/ps, /api/show 모두 200·타입 검증 성공.
- `GET /api/models` 200: 설치 모델 5개. 이 목록에 있는 `gemma4:e4b-it-q4_K_M`을 선택했다. 다운로드·모델 자동 교체 없음.
- `POST /api/models/show` 200: capabilities=[completion, vision, audio, tools, thinking], thinking={values:[false,true], default:true}. 두 boolean 값은 관측 메타데이터에서 선택했으며 다른 모델 지원을 추정하지 않았다.
- 생성 설정: 전체 deadline 120초, temperature=0, num_predict=1024, num_ctx=4096, keep_alive=5m. 3개 합성 요청은 서로 별도의 system/user 메시지만 포함한다.
- 합성 입력: reply를 소문자 hello로 반환하도록 요청. format은 type=object, properties.reply.type=string, required=[reply], additionalProperties=false.

### 초기 실기 실패 (120초)

- 2026-11-08 18:36~18:38 KST, `synthetic-stage3-1`: think=false, expose_thinking=false 요청이 120.037초 뒤 HTTP 504로 종료되었다.
- 응답: code=timeout, request_id=synthetic-stage3-1, retryable=true. 제공자 원문이나 합성 질문을 오류에 노출하지 않았다.
- 대기 중 실제 /api/ps는 200, models=[]였다. 이 결과만으로 모델 로드 지연·GPU 계산 상태·실패 원인을 확정하지 않는다.
- 구조화 생성 성공과 사고 옵션 실제 적용은 이 요청에서 확인하지 못했다. timeout 뒤 원격 계산이 종료됐다고 주장하지 않는다.
- 다음 진단: 같은 모델·합성 입력으로 프로세스에만 FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS=300을 주입해 수동 재검증한다. 실제 .env·예제 기본값·모델은 바꾸지 않고, 서버에 자동 재시도를 추가하지 않는다.

- 300초 추가 진단 대기 중 `/api/ps`가 선택 모델 `gemma4:e4b-it-q4_K_M`을 반환하는 상태로 바뀌었다(HTTP 200, size_vram=257152777 bytes). 모델 로드 관찰과 생성 완료를 구분하며, 이 숫자만으로 GPU/CPU 배치나 초기 timeout의 원인을 확정하지 않는다.

### 300초 프로세스 한정 진단 결과

세 요청 모두 HTTP 200, request_id 보존, value={"reply":"hello"}, done=true, done_reason=stop을 확인했다. JSON Schema 검증은 실제 앱의 응답 변환 경로에서 수행되었다.

<!--prettier-ignore-->
| think | expose_thinking | 경과 시간(초) | 최상위 사고 문자 수 | raw_response의 thinking 키 |
| --- | --- | --- | --- | --- |
| false | false | 147.105 | 0 | 없음 |
| true | true | 2.272 | 309 | 있음 |
| true | false | 1.935 | 0 | 없음 |

- 첫 성공의 Ollama metrics: load_duration=84.979초, prompt_eval_duration=59.629초, eval_duration=2.409초. 응답이 보고한 시간이며, 초기 120초 요청의 내부 단계나 정확한 하드웨어 원인을 역산해 확정하지 않는다.
- 모델이 실제로 사고 문자열을 생성한 응답과 숨김 응답을 구분했다. think=true/expose=true에서 사고가 관측되었고, think=true/expose=false에서는 생성 설정을 유지한 채 표시가 제거되었다. 사고 원문은 저장소에 기록하지 않았다.
- 사용자 제공 Windows 로그에는 2026-11-08 04:48:05 +09:00의 model metadata/blob 파일 누락 오류가 있었다. 해당 blob과 이번 선택 모델을 연결할 정보 및 시계 일치 확인이 없어 초기 timeout 원인으로 단정하지 않는다. 선택 모델의 후속 생성은 실제 성공했다. 모델 삭제·재다운로드·Windows 설정 변경은 하지 않았다.
- 후속으로 실제 서버 설정의 120초 deadline에서 warm 요청을 검증했고, 아래와 같이 모두 성공했다.

### 기존 120초 설정의 warm 실기 결과

실제 서버 설정은 수정하지 않고 300초 환경변수 override가 없는 새 프로세스에서 확인했다. 세 요청 모두 HTTP 200, value={"reply":"hello"}, done=true, done_reason=stop, 각 request_id 보존을 검증했다.

<!--prettier-ignore-->
| think | expose_thinking | 경과 시간(초) | 최상위 사고 문자 수 | raw_response의 thinking 키 |
| --- | --- | --- | --- | --- |
| false | false | 11.975 | 0 | 없음 |
| true | true | 2.177 | 313 | 있음 |
| true | false | 1.851 | 0 | 없음 |

### 완료 판정과 남은 경계

- PLAN 3단계의 회귀 검사, 실제 모델 목록→상세→실험 확인, 메타데이터 기반 사고 옵션 선택과 표시 제어, 재현 문서 작성이 모두 완료되었다.
- 실제 성공 범위는 관측 버전 0.34.3 및 선택 모델 gemma4:e4b-it-q4_K_M이다. 나머지 설치 모델의 옵션·성능은 확인하지 않았다.
- 기존 120초 제한에서 초기 생성은 timeout이었다. 300초 프로세스 한정 진단에서는 첫 성공 147.105초, 기존 설정의 warm 확인에서는 3회 모두 120초 안에 성공했다. 초기 120초 성공이나 모든 환경의 성능을 보장하지 않는다.
- 제공된 과거 blob 누락 로그의 원인은 이번 확인으로 해결했다고 주장하지 않는다. 재현 시에는 해당 모델/해시와 시각이 일치하는 Windows 로그로 별도 진단한다.
- 웹 연결·실제 사용자 자료·면접 진행·세션 저장은 확인하지 않았다. 루트 .env와 실제 서버 .env, Windows 영구 설정은 변경하지 않았다.
- 3단계에서 변경한 파일은 PLAN.md·서버 README·이 작업 기록뿐이다. 기존 2단계 소스 변경은 유지했고 커밋·푸시는 요청하지 않아 수행하지 않았다.
