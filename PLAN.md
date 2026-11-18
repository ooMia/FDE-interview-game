# PoC 화면을 위한 최소 API 인터페이스 작성 계획

계약·라우터·문서화 3단계는 완료했다. [완료 기록](docs/tasks/2026-11-08-core-api-contracts.md)이 당시 검증과 미구현 범위를 소유한다. 계약 완료 당시 신규 10개 API는 모두 `501`이었으며, 성공 응답 타입 선언을 실행 완료로 해석하지 않는다.

# 모델 조회와 실험 호출 API 실행 계획

- 상태: done
- 작성일: 2026-11-08
- 사용자 선택: 모델 목록·설정 조회와 실험 호출 API를 먼저 실행한다.

**Goal:** `/docs` 또는 HTTP 클라이언트에서 설치 모델을 조회하고, 선택한 모델에 텍스트 대화와 JSON Schema를 전달해 검증된 결과를 받는다.

**Architecture:** 기존 `httpx`와 동적 호스트 조회를 재사용하는 작은 비동기 `OllamaGateway`를 둔다. 라우터는 HTTP 입출력과 오류 변환, gateway는 Ollama 통신·응답 검증을 담당한다. 면접 진행 엔진이나 제공자 추상화 프레임워크를 추가하지 않는다.

**Tech Stack:** 기존 Python 3.12 이상·uv·FastAPI·Pydantic·httpx·Ollama SDK 타입. 런타임 JSON Schema 검증에 `jsonschema`, 오프라인 참조 registry에 `referencing`을 추가하고 lockfile에 반영한다.

**Spec:** [기존 HTTP 계약과 결정](docs/tasks/2026-11-08-core-api-contracts.md), [타입 정본](apps/server/src/server/api/contracts.py), [모델 호출 조사](docs/research/ollama-server-interface.md). 이 문서는 해당 계약의 다음 실행 범위를 정하며 조사 문서의 전체 세션 실행 제안을 한꺼번에 구현하지 않는다.

## 범위와 기본 결정

<!--prettier-ignore-->
| 앱 API                       | 실제 Ollama 호출                 | 성공 응답               |
| ---------------------------- | -------------------------------- | ----------------------- |
| GET `/api/models`            | GET `/api/tags`                  | 기존 `ModelList`        |
| POST `/api/models/show`      | POST `/api/show`                 | 기존 `ModelDetail`      |
| POST `/api/experiments/chat` | POST `/api/chat`, `stream=false` | 기존 `ExperimentResult` |

- 나머지 프로필·면접 API 7개는 기존 `501` 계약을 유지한다. 웹 수정·프록시·CORS·프로필 로딩은 이번 범위 밖이다.
- 호출자는 시스템 메시지·대화 이력·모델·옵션·출력 스키마를 명시한다. 컨텍스트 초기화는 요청에서 과거 메시지를 제외하는 방식이며 서버에는 이력을 저장하지 않는다.
- `request_id`는 이번 단계에서는 상관관계 식별자다. 동일 ID 재전송의 결과 재사용·충돌 감지·exactly-once는 보장하지 않는다. 자동 재시도·모델 교체·자동 요약은 하지 않는다.
- `think` 생략과 `false`를 구분해 전달한다. `expose_thinking`은 Ollama 생성 설정에 넣지 않는다. 모델 상세는 관찰한 메타데이터이며 옵션 지원 또는 실효 설정을 추정해 채우지 않는다.
- 주소는 기존 resolver로 요청마다 조회한다. 기본값이 있는 환경 의존 문자열을 코드에 추가하지 않으며 루트 자격증명 `.env`는 읽지 않는다.
- 새 필수 환경변수 `FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS`를 유한한 양수로 정의한다. `.env.example`의 초기 예시는 `120`초로 하고 단위·콜드 로드 영향·실패 동작을 주석에 쓴다. 기존 10초 HTTP 설정은 조회 및 기존 probe용으로 유지한다.
- 실행은 현재 세션에서 순차적으로 진행한다. 각 단계는 실패 테스트 → 최소 구현 → 통과 확인 순서로 수행하며 커밋·푸시는 별도 사용자 요청에 따른다.

## 검토할 실패 조건

1. 조회가 실패하거나 설치 모델 목록이 비어도 기본 모델로 대체하지 않는다.
2. 전송한 메시지·설정·JSON Schema와 미지정 옵션이 변조되지 않는다.
3. HTTP 200이어도 미완료·잘린 생성·잘못된 JSON·스키마 위반은 성공이 아니다.
4. 사고 표시를 끄면 최상위 사고 필드뿐 아니라 원문 응답 사본의 사고 필드도 제거한다.
5. 호스트 조회·연결·생성 제한 시간과 upstream 오류를 구별하고 정리되지 않은 클라이언트를 남기지 않는다.

## 1. 모델 목록과 상세 조회를 실행한다

**변경 위치:** 신규 `apps/server/src/server/ollama_gateway.py`, 기존 `api/models.py`, `api/errors.py`와 앱 조립. 테스트는 신규 `apps/server/tests/test_ollama_gateway.py`, `test_model_routes.py`에 둔다.

**인터페이스:**

- `OllamaGateway(settings: Settings, *, resolver: Callable[[], str], transport: httpx.AsyncBaseTransport | None = None)`
- `async list_models() -> ModelList`
- `async show_model(body: ModelShowRequest) -> ModelDetail`
- FastAPI 의존성 `get_ollama_gateway() -> OllamaGateway`가 실제 설정·resolver를 조립한다. 테스트에서는 의존성을 교체한다.
- `OllamaCallError`는 기존 `ErrorCode`, 안전한 메시지, 선택적 요청 ID와 재시도 가능 여부를 운반한다. HTTP 상태 결정은 API 계층에서 한다.

- [x] 합성 목록·상세 응답, 빈 목록, 존재하지 않는 모델, 연결 실패를 MockTransport로 재현하는 실패 테스트를 먼저 작성한다.
- [x] resolver는 비동기 경로에서 `asyncio.to_thread`로 호출한다. 요청당 `httpx.AsyncClient`를 context manager로 열고 닫으며 `trust_env=False`, redirect 추적 비활성화를 명시한다. 주소 조회 실패 시 HTTP를 시도하지 않는다.
- [x] JSON object와 오류 envelope를 검사하고 SDK 응답 타입으로 검증한다. 목록은 `models` 배열 존재를 확인하며 빈 배열은 유효하다. 상세는 `details` object를 확인하고, `capabilities`·`thinking` 등 선택적 확장 메타데이터는 있으면 보존하고 없으면 추정하지 않는다.
- [x] 두 모델 라우터를 gateway에 연결한다. 모델명은 query/path 문자열 조합 없이 JSON body로 전송해 `/`, `:`를 포함한 이름도 그대로 처리한다.
- [x] 오류를 아래 표로 변환한다. 모델 라우터에서 `501` 선언을 제거하고 실제 오류 모델을 OpenAPI에 선언한다.
- [x] `cd apps/server && uv run --locked pytest tests/test_ollama_gateway.py tests/test_model_routes.py -q` 통과를 확인한다.

## 2. 실험 호출과 구조화 응답 검증을 실행한다

**변경 위치:** gateway에 `async chat(body: ExperimentRequest) -> ExperimentResult` 추가. 신규 `apps/server/src/server/experiment_response.py`는 스키마 검사·최종 응답 변환을 맡고, 기존 실험 라우터는 gateway를 호출한다. 신규 테스트는 `test_experiment_routes.py`에 둔다.

**변환 인터페이스:** `parse_experiment_response(payload: dict[str, JsonValue], body: ExperimentRequest) -> ExperimentResult`.

- [x] 요청의 system/user/assistant 순서, 옵션·명시적 keep_alive, `think` 생략/false/문자열, format을 보존하는 전송 테스트를 먼저 작성한다. `body.request.model_dump(mode="json", exclude_none=True)`를 사용하며 `expose_thinking`과 앱 요청 ID는 Ollama body에 넣지 않는다.
- [x] `format`을 Draft 2020-12 JSON Schema로 검사한다. `jsonschema`의 schema 검사와 외부 resource retrieval이 차단된 registry를 사용한다. 외부 `$ref`·`$dynamicRef`는 송신 전에 거부하고 내부 참조는 허용한다. 스키마 문법·지원하지 않는 dialect·참조 오류는 FastAPI 기본 형태의 `422`로 반환하며 원격 스키마를 조회하지 않는다.
- [x] 스키마가 유효하면 기존 resolver와 설정된 전체 생성 제한 시간 안에서 한 번만 호출한다. `asyncio.timeout` 범위에는 주소 조회·HTTP·응답 검증을 포함하고, chat의 HTTP timeout도 생성 설정을 사용한다. CPU 동기 검증은 별도 작업 스레드에서 수행하며 deadline 이후에는 결과를 반환하지 않는다. timeout이 원격 GPU 계산 중단을 보장한다고 설명하지 않는다.
- [x] 기존 `parse_structured_response`의 완료 envelope·assistant·metrics 검증을 재사용한다. 동적 JSON 값은 유한한 수만 허용하는 `RootModel[JsonValue]`로 파싱하고 요청 스키마로 다시 검증한다. `done=true`, `done_reason=stop`만 성공으로 인정한다. 불완전 JSON·NaN/Infinity·타입 불일치·출력 스키마 위반은 `invalid_output`이다.
- [x] `value`에는 검증된 JSON 값, `content`에는 최종 내용 원문, `metrics`에는 기존 필드를 넣는다. `raw_response`는 SDK 기본값을 덧붙이지 않은 수신 JSON의 깊은 사본이다. `expose_thinking=false`이면 `thinking=null`이며 사본의 `thinking` 키를 재귀적으로 제거한다. true이면 모델이 제공한 사고를 별도로 반환한다. 요청·수신 원본은 수정하지 않고 사고를 content/value에 합치지 않는다.
- [x] 실험 라우터의 `501`을 제거한다. 오류 응답에는 해당 `request_id`를 유지하며 제공자의 원문 오류·프롬프트·사고를 메시지에 그대로 노출하지 않는다.
- [x] `cd apps/server && uv run --locked pytest tests/test_ollama_gateway.py tests/test_experiment_routes.py -q` 통과를 확인한다.

### 공통 HTTP 오류 매핑

<!--prettier-ignore-->
| 상황                                       | HTTP / ApiError.code    | retryable |
| ------------------------------------------ | ----------------------- | --------- |
| 호스트 조회 실패                           | 503 / `host_resolution` | true      |
| 연결·전송 실패                             | 503 / `connection`      | true      |
| HTTP 또는 전체 생성 timeout                | 504 / `timeout`         | true      |
| show/chat에서 upstream 404                 | 404 / `model_missing`   | false     |
| upstream 429·503                           | 503 / `overloaded`      | true      |
| 그 밖의 upstream 비정상 HTTP·오류 envelope | 502 / `upstream_error`  | false     |
| JSON·wire·완료 상태·출력 스키마 검증 실패  | 502 / `invalid_output`  | false     |

입력 검증·잘못된 스키마는 기본 `422` 형식을 유지한다. 모호한 HTTP 400을 `unsupported_setting`으로 추측하지 않는다. retryable은 호출자 판단용 정보이며 서버의 자동 재시도를 의미하지 않는다. 취소는 일반 오류로 삼켜 재실행하지 않으며 HTTP 클라이언트를 정리한다.

## 3. 회귀 검사와 실기 확인 문서를 마무리한다

- [x] 기존 `test_api_routes.py`를 수정해 미구현 7개만 501을 기대하도록 한다. 구현된 3개는 gateway 교체를 사용하는 테스트로 옮기고 OpenAPI의 200·실제 오류 선언을 검증한다. 기존 기본 입력 422 검사는 유지한다.
- [x] `.env.example`만 사용하는 fixture를 유지하고 새로운 설정의 필수·유한 양수·환경변수 우선순위를 테스트한다. 개발자의 실제 `.env`를 테스트에서 읽지 않는다.
- [x] 빈 모델 목록·모델명 전달·메타데이터 확장 보존·두 번의 요청 간 이력 격리·사고 표시 on/off·읽기 timeout·전체 deadline·HTTP 200 오류 envelope·잘못된 JSON·외부 스키마 참조 차단을 테스트한다. 성공과 실패 후 클라이언트가 닫히는 것도 확인한다.
- [x] 서버 README와 새 작업 기록 `docs/tasks/2026-11-08-model-experiment-execution.md`를 갱신한다. 기존 계약 완료 기록은 과거 결과로 보존한다. 새 기록은 구현된 3개와 아직 501인 7개, 생성 제한 시간, request_id의 현재 의미를 구분한다.
- [x] 저장소 루트에서 `git diff --check`, `apps/server`에서 `uv run --locked pytest`, `uv run --locked pyright`, `uv run --locked ruff check .`를 실행한다. 기존 실패는 시작 전 결과와 비교해 기록하고 새 오류를 남기지 않는다.
- [x] 자동 검증 완료 뒤 Windows Ollama가 접근 가능하면 `/docs` 또는 HTTP 클라이언트에서 목록→상세→실험 순서로 확인한다. 반환된 설치 모델을 사용하고 모델을 자동 설치하지 않는다. 합성 질문과 `{ "type": "object", "properties": { "reply": { "type": "string" } }, "required": ["reply"], "additionalProperties": false }`로 JSON 결과를 확인한다.
- [x] 사고 옵션은 상세 메타데이터가 제공하는 값으로 확인한다. 값이 없으면 미확인으로 기록하고 지원을 추정하지 않는다. API가 설정을 전달했다는 증거와 실제 모델이 적용했다는 증거를 구분한다.

## 완료 기준과 현재 증거

구현 완료는 세 API가 mock 통신을 통해 정상 결과·실패를 재현하고 회귀 검사가 통과하는 상태다. 실제 Windows 검증은 별도 결과로 기록한다. 호스트가 오프라인이면 로컬 구현 완료와 실기 미검증을 구분하며 실제 추론 성공을 주장하지 않는다.

계획 작성 시점의 기준선: 서버 테스트 90개 통과, `apps/server`에서 Pyright 0 오류. 저장소 루트에서 실행한 Pyright는 루트 `typings/server` 생성 스텁을 참조하며 심볼 오류 5건이 있다. 이번 구현에서는 자체 모듈 스텁을 늘리지 않고 서버 프로젝트 설정으로 검증한다. 이 계획 작성으로 해당 스텁이나 실행 코드는 변경하지 않았다.

참고한 공식 문서: [설치 모델 목록](https://docs.ollama.com/api/tags), [모델 상세](https://docs.ollama.com/api-reference/show-model-details), [채팅 요청·응답](https://docs.ollama.com/api/chat), [사고 옵션](https://docs.ollama.com/capabilities/thinking), [오류](https://docs.ollama.com/api/errors). Context7에서 확인한 최신 문서이며 설치된 Windows 버전과의 실제 호환성은 실기에서 확인한다.

1단계 구현 검증: 모델 조회 2개 실행, 나머지 8개는 501. 서버 테스트 114개 통과·Pyright 0 오류. 기존 Ruff import 정렬 오류 1건 유지. [작업 기록](docs/tasks/2026-11-08-model-experiment-execution.md)을 참조한다.

2단계 구현 검증: 서버 테스트 193개 통과·Pyright 0 오류·변경 파일 Ruff 통과. 기존 Ruff I001 2건은 별도 기록했다. 실험 호출까지 3개 API가 실행되며 프로필·면접 7개는 501이다. `ExperimentRequest`·`ExperimentResult`는 Gateway의 API 계층 역참조를 피하도록 `ollama_types.py`가 소유하고 HTTP 계약에서 재노출한다. JSON Schema 검증은 `jsonschema`, 오프라인 참조 registry는 직접 사용하는 `referencing`을 명시 의존성으로 선언했다. 생성 제한 시간 환경변수는 새로 설정해야 한다. 2단계 종료 당시에는 3단계 Windows 실기·전체 인수 확인을 별도로 남겼으며, 아래 3단계 완료 증거가 후속 결과다.

3단계 완료 증거: 서버 테스트 193개·Pyright·전체 Ruff·git diff --check 통과. Windows Ollama 0.34.3에서 모델 목록 5개·선택 모델 상세 조회 200, gemma4:e4b-it-q4_K_M의 구조화 생성·사고 표시 on/off 성공을 확인했다. 초기 120초 요청은 504였고, 같은 모델의 프로세스 한정 300초 진단은 첫 성공 147.105초였다. 기존 120초 설정으로 돌아온 warm 요청 3회도 모두 200·스키마 검증 성공이었다. thinking.values=[false,true]를 관측해 선택했고 실제 사고 반환·숨김을 구분했다. 실제 .env·모델 설치·Windows 설정 변경·커밋·푸시는 수행하지 않았다. 관측 시간·metrics·미검증 경계는 [작업 기록](docs/tasks/2026-11-08-model-experiment-execution.md#3단계-회귀-검사와-실기-확인)을 참조한다.

# 실험 화면 API 연결을 위한 다음 구현

## 1. API 호출과 개발 연결을 준비한다

- [x] native fetch 기반 목록·상세·실험 호출 모듈과 최소 TypeScript 계약을 준비한다.
- [x] 상대 경로 `/api`를 로컬 BE로 전달하고 개발 프록시 timeout·proxyTimeout을 330초로 둔다.
- [x] 서버 예제 생성 제한을 300초로 변경한다. 실제 `.env`는 변경하지 않고 적용·재시작을 안내한다.
- [x] API 오류·422 detail·네트워크 오류를 보존하고 자동 재시도하지 않는다.
- 검증·실기 결과: [작업 기록](docs/tasks/2026-11-08-web-api-foundation.md).

## 2. 실험 화면의 입력과 실행을 연결한다

- [x] JSON ChatRequest를 정본으로 삼고 모델·think·temperature 폼을 동기화한다. 모델 목록·상세와 지원 여부 미확인을 표시한다.
- [x] UUID request_id와 expose_thinking을 별도로 보내며 단일 요청 실행·입력 잠금·경과 시간·화면 이동 중 메모리 상태 유지를 구현한다.
- [x] 송신 스냅샷·value·content·thinking·raw_response·metrics와 실패를 표시한다. 기존 B1–B4 PoC를 유지한다.

- 구현·검증 기록: [실험 화면 작업](docs/tasks/2026-11-08-experiment-screen.md).

## 3. 화면 검증과 실행 문서를 마무리한다

- [x] 입력 동기화·중복 실행 방지·화면 이동·성공·실패에 대한 UI 테스트와 브라우저 실기를 수행한다.
- [x] 실행 문서와 구조 문서에 화면 연결 완료 범위를 반영한다.

3단계 인수 재검증: [검사 재실행·실행 문서 정리](docs/tasks/2026-11-08-experiment-acceptance.md). 제품 코드는 유지하고 서버 README의 120초·웹 연결 미구현 안내를 정정했다.

# JD 프로필 조회 API와 준비 화면을 연결한다

상태: 완료. 작업별 명세·품질 리뷰와 전체 리뷰 승인. [구현 계획](docs/superpowers/plans/2026-11-08-profile-preparation.md)과 [설계·완료 기준](docs/superpowers/specs/2026-11-08-profile-preparation-design.md)을 따른다.

- [x] 1. MVP 카탈로그 파일 로더와 선택적 콘텐츠 경로 설정을 구현한다.
- [x] 2. 프로필 목록·상세 API와 안전한 404/503 응답을 연결한다.
- [x] 3. 준비 화면의 선택·상세·지원 자료·PoC 미리보기를 연결하고 검증·실행 문서를 갱신한다.

실행 방식: 작업별 새 구현 서브에이전트 → 명세·품질 리뷰 → 전체 리뷰. 같은 작업에서 실제 수정·검증이 3회 연속 실패하면 모델 격상 없이 중단·보고한다. 실제 면접 시작·새 JD 생성·영속 저장은 후속 범위다.

3단계 구현·검증 증거는 [작업 기록](docs/tasks/2026-11-08-profile-preparation.md)에 기록한다. 작업별·전체 리뷰는 수정 사항 없이 승인됐다. 검증과 리뷰 범위는 작업 기록을 따른다.
