# FDE 서버

## 환경 설정

최초 실행 전에 `apps/server`에서 `.env.example`을 `.env`로 복사한다(기존 `.env`는 유지).

```sh
cp -n .env.example .env
uv sync --locked
```

[서버 환경변수 예제](.env.example)에 필수 여부·값 형식·조회 명령·실패 영향이 주석으로 있다.
`pydantic-settings`가 실행 위치와 무관하게 `apps/server/.env`를 읽고, 셸 환경변수가 우선한다.
루트 `.env`는 MCP/Tunnel 자격증명용이며 서버에서 읽지 않는다. 실제 `.env`는 Git에서 제외한다.
컨테이너에서는 같은 `FDE_*` 환경변수를 직접 주입한다. 서버 코드는 환경별 기본 문자열을 숨겨두지 않으므로
필수 설정이 없거나 값이 잘못되면 시작/진단 전에 ValidationError가 발생한다. probe에서는 `invalid_settings`와 `http_attempted=false`로 표시한다.

호스트명·선택 대역·프로토콜·포트·진단 모델·조회/HTTP timeout·전체 생성 deadline·기본 keep_alive·API 제목을 설정할 수 있다.
세션 요청의 명시 설정은 기본값보다 우선한다. 서버 초기화 설정 변경 후에는 재시작한다.
API 경로·role·이벤트·오류 식별자는 환경값이 아닌 프로토콜 계약이다.

선택적 `FDE_PROFILE_CONTENT_DIR`는 JD 콘텐츠 루트다. 예제의 `../../content/jd-research`처럼
상대 경로는 실행 위치와 무관하게 `apps/server` 기준으로 해석한다.
`catalog/initial-mvp.json`, `schemas/mvp-catalog.schema.json`, 카탈로그에서 채택한
`profiles/<profile_id>.json`이 필요하며 참고·제외·그 밖의 JSON은 자동 등록하지 않는다.
미설정은 `None`으로 허용하며 프로필 API만 `503 profile_unavailable`을 반환한다.
health·모델·실험 API는 프로필 콘텐츠에 의존하지 않는다. 빈 값이나 공백은 설정 오류다.
프로필 요청마다 설정된 카탈로그와 채택된 파일 전체를 읽고 검증한다.
실제 `.env`의 설정 적용은 별도로 수행한다.

## 실행

```sh
uv run --locked uvicorn server.main:app --reload --reload-dir src
```

기존 `.env`에 JD 경로가 없으면 이번 실행에만 경로를 명시할 수 있다.

```sh
FDE_PROFILE_CONTENT_DIR=../../content/jd-research uv run --locked uvicorn server.main:app --reload --reload-dir src
```

이 경로는 `apps/server` 기준이다. 개인 `.env`를 갱신하지 않아도 프로필 API를 사용할 수 있다.

## Windows Ollama 주소

`apps/server`에서 실행하면 `FDE_OLLAMA_HOSTNAME`을 조회하고
`FDE_OLLAMA_IPV4_NETWORK`의 사용 가능한 IPv4 하나를 선택해 설정된 protocol/port의 URL을 출력한다.

```sh
uv run --locked python -m server.ollama_host
```

Python 호출과 실제 연결 확인:

```sh
uv run --locked python - <<'PY'
import httpx
from server.ollama_host import resolve_windows_ollama_url

url = resolve_windows_ollama_url()
with httpx.Client(base_url=url, timeout=10, trust_env=False) as client:
    response = client.get('/api/version')
    response.raise_for_status()
    print(url, response.json())
PY
```

모든 OS에서 오픈소스 `python-zeroconf`의 공개 `AddressResolverIPv4`로 mDNS A 레코드를 직접 조회한다.
OS 명령 실행, OS별 분기나 고정 IP fallback은 사용하지 않는다. mDNS에서 사용 가능한 LAN 주소가 없으면 같은 호스트명을 시스템 DNS로 보완 조회한다.
조회 timeout은 `FDE_OLLAMA_DISCOVERY_TIMEOUT_SECONDS`이며 응답이 있으면 먼저 끝날 수 있다. 기존 Python 인자의
`observation_seconds` 이름은 호환성을 위해 유지하며 현재 의미는 조회 timeout이다.
주소는 호출마다 재조회하고, 같은 IP의 중복 응답은 합친다. 후보 없음·여러 후보는 오류다.
조회마다 Zeroconf 인스턴스를 닫아 소켓·작업 스레드를 정리한다.

대상은 설정된 같은 `.local` 호스트명으로 조회되어야 한다. mDNS가 사용할 LAN 주소를 반환하지 않으면 시스템 DNS를 보완 사용하며, 두 경로 모두 설정된 LAN의 네트워크/브로드캐스트 주소를 제외하고 정확히 하나의 후보만 허용한다. UDP 5353 multicast가 차단된
네트워크·VLAN·일부 컨테이너 환경에서 자동 발견을 보장하지 않는다.
현재 실기 검증은 macOS → Windows 경로이며 Windows/Linux 클라이언트 실기는 별도다.
[공식 호스트 조회 예제](https://github.com/python-zeroconf/python-zeroconf/blob/master/examples/resolve_address.py)

조회 자체는 Ollama 실행 여부를 검사하지 않는다.
실제 연결 증거는 [작업 기록](../../docs/tasks/2026-11-08-dynamic-windows-host.md)을 참고한다.

## Ollama 요청·응답 타입

타입 정본은 [`server.ollama_types`](src/server/ollama_types.py)다.
공식 `ollama` SDK의 공개 `Message`, `Options`, `ChatResponse`와 모델 조회 응답을 재사용한다.
앱 세션 요청·구조화 결과·오류·stream 이벤트는 Pydantic으로 정의한다.

```python
from pydantic import BaseModel, ConfigDict
from server.ollama_types import ModelConfig, RuntimeOptions, build_chat_request


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    reply: str


config = ModelConfig(
    model="gemma4:e4b-it-q4_K_M",
    system_prompt="한국어로 답하고 지정된 JSON 형식을 따른다.",
    options=RuntimeOptions(temperature=0, num_ctx=8192, num_predict=512),
    think=False,
)
request = build_chat_request(config, [], "면접 질문을 하나 만들어줘.", Reply)
payload = request.model_dump(mode="json", exclude_none=True)
# payload는 httpx POST /api/chat의 json= 또는 AsyncClient.chat(**payload)에 사용 가능.
# 네트워크 응답 JSON은 다음과 같이 검증한다:
# parsed = parse_structured_response(response.json(), Reply)
# parsed.value: Reply, parsed.raw: SDK ChatResponse (사고/지표 포함; 내부용)
```

`build_chat_request`는 설정·이력을 복사하고 system/user 메시지와 JSON Schema를 조립한다.
호출 전 registry에서 `PromptRequest.response_schema_id`를 응답 타입으로 해석해야 한다.
`parse_structured_response`는 `done=true`, 종료 이유 `stop`, assistant content와 응답 타입을 검증한다.
실패는 `ValueError`/Pydantic `ValidationError`로 전달된다. 이 단계에서 세션을 변경하지 않는다.
원본 HTTP JSON을 넘기면 wire 타입까지 검사할 수 있다. SDK 객체를 넘기면 SDK가 이미 적용한 타입 변환은 되돌릴 수 없다.

앱 요청은 strict 및 extra-forbid다. `RuntimeOptions`는 SDK 옵션을 상속하며 실험용 추가 필드는 JSON 값만 허용한다.
현재 앱 정책은 `num_ctx`·`num_predict` 양의 정수, temperature 유한한 0 이상 수다.
옵션의 모델별 지원 여부와 think 지원값은 별도 검증해야 하며, 타입 검사 성공이 Ollama 수용을 보장하지 않는다.
`think=None`은 요청에서 생략되어 모델 기본값을 사용한다. `expose_thinking`은 생성 옵션과 별개다.

`StructuredResult[T]`는 기본적으로 thinking을 포함하지 않는다. 선택적으로 노출할 때만 값을 넣는다.
`ParsedResponse[T].raw`에는 사고 원문이 있을 수 있으므로 그대로 웹 응답에 보내지 않는다.
stream 타입은 이벤트 계약만 정의하며 실제 streaming·세션 관리·라우터는 아직 구현하지 않았다.

JSON Schema는 정적 사본 없이 `PromptRequest.model_json_schema()` 또는
`StructuredResult[Reply].model_json_schema()`로 생성한다.
[조사와 전체 호출 계약](../../docs/research/ollama-server-interface.md)을 참고한다.

## Windows 응답 단계별 검증

`apps/server`에서 실행한다. 모델을 생성하거나 Windows 설정을 변경하지 않는 조회다.

```sh
uv run --locked python -m server.ollama_probe
```

동적 주소 선택 후 `/api/version`, `/api/tags`, `/api/ps`, `/api/show`를 각각 조회한다.
show의 대상 모델은 `FDE_OLLAMA_PROBE_MODEL`이다. 이 모델이 없을 때의 실패를 전체 서버 다운으로 해석하지 않는다.
모든 응답이 HTTP 200 및 대응 타입 검증을 통과해야 종료 코드 0, 그 외는 1이다.
SDK 타입의 기본 변환 정책이 적용되며, 메타데이터 검증은 실제 추론·구조화 생성 검증을 대신하지 않는다.

<!--prettier-ignore-->
| 출력 stage/code | 확인된 실패 | 아직 단정할 수 없는 것 |
| --- | --- | --- |
| configuration / invalid_settings | 필수 환경값 누락·타입/범위 오류 | Windows 상태 |
| discovery / discovery_permission_denied | mDNS 소켓 권한 오류가 전달됨 | Windows 상태 |
| discovery / discovery_failed | 라이브러리의 mDNS 소켓·탐색 오류가 전달됨 | Ollama 실행 여부 |
| discovery / no_lan_address | 조회 timeout 내 사용 가능한 지정 대역 응답 없음 | 서버 중단·방화벽 문제 |
| discovery / ambiguous_lan_address | 지정 대역 후보 여러 개 | 올바른 Windows 대상 |
| connect / permission_denied | 로컬 권한 거부 errno 확인 | 원격 접속 불가 여부 |
| connect / connection_refused | 접속이 거부됨 | 프로세스 중단과 방화벽 reject 중 원인 |
| connect / connect_timeout, connection_error | 연결 성립 실패 | 방화벽·경로·서버 중 원인 |
| response / read_timeout, protocol_error | 연결 이후 응답 대기·프로토콜 실패 | 모델/서버 전체 상태 |
| transport / transport_timeout, transport_error | 기타 전송 실패 | 원격 서버 중단 여부 |
| http / http_status, upstream_error | HTTP 오류 또는 error 응답 | 정상 응답 타입 적합성 |
| json / invalid_json | HTTP 200 본문을 JSON으로 해석 불가 | 응답 타입 적합성 |
| schema / schema_validation | JSON은 유효하나 지정 타입 검증 실패 | 네트워크 문제 |
| validated / ok | 해당 경로 HTTP·JSON·타입 검증 성공 | 다른 경로나 모델 추론 성공 |

주소 선택 실패에서는 `http_attempted=false`다. HTTP 요청을 보내지 않은 실패를
“Windows 응답 실패”나 “서버 다운”으로 보고하지 않는다.
mDNS 조회 timeout은 `FDE_OLLAMA_HTTP_TIMEOUT_SECONDS`의 HTTP connect/read timeout과 다르다. 주소를 얻지 못한 경우 HTTP 요청은 하지 않는다.
증거: [타입 작업 기록의 실제 응답 재검증](../../docs/tasks/2026-11-08-ollama-types.md#실제-windows-응답-재검증과-실패-분류).

## 테스트 분류와 개별 실행

`apps/server`에서 실행한다. 마커는 [pyproject.toml](pyproject.toml)에 등록되어 있고 오타는 `--strict-markers`로 거부한다.

```sh
uv run --locked pytest -m unit
uv run --locked pytest -m integration
uv run --locked pytest  # 두 그룹 전체
```

- `unit`: resolver의 대역 선택·실패 처리, probe 오류 분류, 요청·응답 타입과 JSON 검증. 외부 mDNS/HTTP I/O는 대체한다.
- `integration`: 실제 dotenv/환경변수 우선순위, 설정에서 요청까지의 전달, FastAPI 앱·OpenAPI, 공식 SDK의 요청 직렬화 → 응답 파싱 → 구조화 검증 연결.

각 테스트 모듈의 `pytestmark`로 분류한다. 새 모듈에도 `unit` 또는 `integration` 중 하나만 지정한다.
통합 테스트의 원격 HTTP만 MockTransport로 대체하므로 Windows·인터넷·모델 설치가 필요하지 않다.
두 그룹 모두 합성 데이터와 예제 환경변수를 사용한다. 실제 Windows 연결은 위 `python -m server.ollama_probe`로 별도 확인한다.
테스트 미수집(exit code 5)을 성공으로 보고하지 않는다.

## 함수 타입 작성 기준

서버 소스와 테스트의 함수는 인자와 반환 타입을 명시한다(`self`·`cls`는 생략).
pytest fixture 인자도 사용하는 함수마다 `pytest.MonkeyPatch`,
`pytest.CaptureFixture[str]`, `pathlib.Path` 등으로 명시한다.
여러 종류의 값을 담는 테스트 상태는 `TypedDict`로 구조를 표현하고,
항상 예외를 발생시키는 목 함수는 `Never`, 자신을 반환하는 메서드는 `Self`를 사용한다.

`uv run --locked pyright`는 소스와 테스트 모두에서 인자 타입 누락과
미확정 타입을 오류로 검사한다. 이 설정은 전체 strict 모드와는 별개다.

## 핵심 화면 HTTP 계약

준비·면접·결과·실험 화면의 요청·응답 타입과 신규 10개 경로를 등록했다.
서버 실행 후 `/docs`와 `/openapi.json`에서 현재 계약을 확인한다.
Pydantic 타입과 등록된 라우터가 정본이며 별도 스키마 사본이나 TypeScript SDK는 없다.

모델 목록 `GET /api/models`와 상세 `POST /api/models/show`는 요청마다 호스트를 조회하고
Ollama `/api/tags`, `/api/show`를 실행한다. 상세 요청 예시는 `{"model":"team/model:q4"}`이다.
연결·호스트 실패는 503, timeout은 504, 모델 없음은 404, 잘못된 upstream 응답은 502다.
모델 설치·자동 재시도는 하지 않는다. 상세의 확장 메타데이터는 보존하며 지원 여부를 추정하지 않는다.
실험 `POST /api/experiments/chat`은 호출자가 보낸 대화·모델·설정으로 `/api/chat`을 한 번 실행한다.
서버에 이력을 저장하지 않으며 새 대화는 과거 메시지를 제외해서 요청한다.
`request_id`는 오류를 포함한 응답의 상관관계 ID이며 중복 실행 방지·결과 캐시를 보장하지 않는다.
`format`은 Draft 2020-12 JSON Schema다. 잘못된 스키마·지원하지 않는 dialect·외부/깨진 참조는
송신 전에 기본 형태의 422로 거부한다. fragment 및 내장 $id를 통한 내부 참조는 허용하며 원격 스키마는 조회하지 않는다.
완료된 assistant 응답의 JSON 값과 스키마를 검증한 결과만 반환한다. 잘리거나 잘못된 출력은 502다.
`think` 생략/false/문자열은 그대로 전달하며 `expose_thinking`은 응답 표시만 제어한다.
false이면 최상위 사고는 null이고 raw_response에서도 thinking 키를 재귀적으로 제거한다.
실제 모델의 사고 옵션 지원 여부를 추정하지 않는다.

**기존 apps/server/.env의 `FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS`도 예제 기준 300초로 설정한 뒤 서버를 재시작한다.**
유한한 양수(초)로, 콜드 로드를 포함한 주소 조회·HTTP·응답 검증 전체 제한 시간이며 초과 시 504다.
CPU 검증·JSON 디코딩은 작업 스레드에서 수행한다. 제한 시간 초과나 취소가 원격 GPU 계산이나
이미 실행 중인 작업 스레드의 종료를 보장하지 않는다. 모델 조회·probe timeout은 기존 설정을 쓴다.

요청 예시(모델명은 `/api/models`에 반환된 설치 모델로 바꾼다):

```json
{
  "request_id": "synthetic-1",
  "request": {
    "model": "example",
    "messages": [{ "role": "user", "content": "Return a JSON object with reply equal to hello." }],
    "format": {
      "type": "object",
      "properties": { "reply": { "type": "string" } },
      "required": ["reply"],
      "additionalProperties": false
    }
  },
  "expose_thinking": false
}
```

프로필 목록 `GET /api/profiles`는 카탈로그의 회사·프로필 순서대로 요약 배열을 반환한다.
요약은 `profile_id`, `profile_version`, `company`, `title`, `persona_role`을 포함하며
확인되지 않은 `company`·`title`은 `null`을 보존한다.
상세 `GET /api/profiles/{profile_id}`는 채택된 프로필의 기존 `JobProfile` JSON 전체를 반환한다.
미등록·참고·제외 ID는 `404 not_found` / `Profile was not found.`다.
경로 미설정·누락 파일·잘못된 콘텐츠는 `503 profile_unavailable` /
`Profile catalog is unavailable.`이며 로컬 경로나 내부 예외를 노출하지 않는다.
두 오류 모두 `request_id=null`, `retryable=false`다. 요청 ID로 파일 경로를 만들지 않는다.

프로필·모델·실험과 실제 면접 경로가 구현되어 있다. 면접 생성과 답변 전송은 `202`로 접수하고 조회로 `generating` → `ready` 또는 종료 상태를 확인한다.
`POST /api/interviews`는 지원 자료, 프로필 ID, 설치 모델 설정, 사전 회고, 정규 질문 1–3개·주제별 후속 질문 0–2개를 받는다. `creation_id`와 답변의 `submission_id`는 동일 내용 재전송을 중복 생성 없이 처리하며, 다른 내용 재사용은 409다.
`GET /api/interviews`는 최근 기록 목록, `GET /api/interviews/{id}`는 진행 상태, 하위 `/answers`·`/interrupt`·`/result`·`/reflections`·`/export`는 각각 답변·중단·결과·회고·전체 JSON 기록이다. 미등록 ID는 404, 상태 충돌은 409, 형식 오류는 422다.
생성 실패는 한 번 재시도한 뒤 안전하게 중단하고 확정한 답변 원문과 호출 기록을 보존한다. 출력 형식과 사후 검증 모두 질문 상한을 적용한다. 모델 응답을 성공처럼 고쳐 쓰지 않는다.
회고는 실제 답변 ID를 참조하며 최대 20개, 제출 후 보존된다. 결과에는 질문·판단 근거·원문 인용이 있지만 점수·능력 부재·채용 판정을 만들지 않는다.
**세션은 서버 프로세스 메모리에 저장된다.** 페이지 새로고침 후 목록으로 복구할 수 있으나 서버 재시작 전에는 내보내야 한다. 내보내기는 설정·자료·프로필·모델 요청과 응답을 포함하는 로컬 기록이며 `ungraded`다.
[면접 런타임 검증 기록](../../docs/tasks/2026-11-10-interview-runtime.md)을 참고한다. 웹은 이 API와 구조화 실험 API를 호출한다.
[웹 실행·사용 안내](../web/README.md)를 따른다.
[실행 구현과 검증 기록](../../docs/tasks/2026-11-08-model-experiment-execution.md)을 참조한다.
[화면별 API 매핑·결정·검증·인계](../../docs/tasks/2026-11-08-core-api-contracts.md)를 참고한다.

## 모델 API 실기 확인

`apps/server`에서 위 실행 명령으로 서버를 시작하고 `http://127.0.0.1:8000/docs`를 연다.

1. `GET /api/models`를 실행한다. 반환된 설치 모델의 정확한 이름을 선택한다. 빈 목록이면 중단하고 모델을 자동 설치하지 않는다.
2. `POST /api/models/show`에 `{"model":"선택한 모델명"}`을 보낸다. `capabilities`와 `thinking` 메타데이터를 확인한다. 옵션 값이 없으면 지원 여부를 미확인으로 남긴다.
3. `POST /api/experiments/chat`에 위 JSON 예시를 보내되 `request.model`을 선택한 모델명으로 바꾼다. 합성 질문만 사용하고, 200 응답의 `value`가 스키마를 만족하며 `raw_response.done=true`, `done_reason=stop`인지 확인한다.
4. 상세 메타데이터가 허용한 `think` 값만 사용해 반복한다. `think`는 생성 설정이고 `expose_thinking`은 표시 설정이다. false일 때 최상위 `thinking=null`이고 raw_response에도 thinking 키가 없어야 한다. true일 때 모델이 사고를 반환했다면 별도 필드에서 확인한다.

요청 설정 전달은 자동 테스트로, 실제 모델 적용은 실기 관찰로 구분한다. 실패 시 HTTP 상태·안전한 오류 코드·request_id를 기록한다.
504는 생성 제한 시간 초과이며 성공으로 처리하지 않는다. 재현을 위해 `.env.example`의 timeout 주석도 확인한다.
실제 관측 모델·버전·결과와 자동 검사 범위는 [실행 검증 기록](../../docs/tasks/2026-11-08-model-experiment-execution.md#3단계-회귀-검사와-실기-확인)을 참조한다.

관측한 실기에서는 초기 120초 요청이 timeout이었고, 같은 모델의 프로세스 한정 300초 진단은 첫 성공까지 약 147초였다.
이후 당시 120초 설정의 warm 요청 3회는 모두 성공했다. 후속 웹 연결 준비에서 예제 기본값은 300초로 변경했다.
이는 임시 보수적 기본값이며 cold/warm·thinking별 지연 상한을 보장하지 않는다. 실제 `.env`에는 별도 적용·재시작이 필요하다.
세부 측정은 위 검증 기록, 현재 예제는 [.env.example](.env.example)을 따른다.

## 면접 기록을 평가 자료로 준비

웹 JSON 내보내기는 `python -m server.evaluation.runtime_review`로 기존 라벨링 CLI용 문항 묶음에 연결한다. [실행·출처·검증 범위](../../docs/runtime-review.md)를 따른다. 자동 판정이나 gold 생성은 하지 않는다.

실제 interviewer의 사전 정의 사례를 각 3회 반복 수집하는 명령은 [실제 모델 반복 실험](../../docs/live-experiments.md)을 따른다. 원본·실패·누락을 보존하며 수집 성공을 G1 통과로 해석하지 않는다.

봉인된 실제 모델 기록과 외부 의미 라벨의 Dataset 연결은 [판정 연결 안내](../../docs/capture-bindings.md)를 따른다. `python -m server.evaluation.bindings`는 생성 없이 준비/연결만 수행한다.

## 일시적인 모델 오류 복구

면접의 연결·호스트 조회·시간 초과·과부하 오류는 1초, 2초 간격으로 최대 두 번 추가 시도한다.
모든 시도가 실패해도 면접을 강제 중단하지 않고 확정 답변과 호출 이력을 보존한다.
웹의 **응답 다시 받기**는 `POST /api/interviews/{id}/retry`로 같은 미완료 단계를 재실행한다.
중복 요청은 진행 중인 작업을 재사용하며 새 답변을 추가하지 않는다. 사용자 중단은 대기·재시도도 취소한다.
브라우저는 생성 대기 경과 시간을 표시한다. 원격 Ollama 계산의 중지는 보장하지 않는다.
서버 프로세스 재시작 후 이어하기 및 영구적인 입력·모델 오류 복구는 이번 변경 범위 밖이다.

2026-11-11 사용자 승인: 직접 mDNS가 무응답일 때만 동일 호스트의 시스템 DNS를 보완 조회한다. 공인·대역 밖·network/broadcast 주소를 제외하고 후보가 정확히 하나일 때만 연결한다. 여러 LAN 후보를 임의 선택하지 않는다.

## 로컬 면접의 복구 계약

- `POST /api/interviews/{id}/retry`: 보존한 현재 생성 단계 재시도. 진행 중 중복 요청은 같은 상태를 반환한다.
- `POST /api/interviews/{id}/resume` + `{ "request_id": "고유 요청 ID" }`: 복기 미제출 중단 기록만 동일 면접 ID로 이어간다. 같은 요청 ID는 재전달해도 중복 생성하지 않는다. 원래 프로필과 모델 설정을 사용한다.
- 서버 재시작/기록 조회 자체는 모델을 호출하지 않는다. 사용자가 이어하기 또는 응답 재시도를 선택한다.
- 일시 연결/시간 초과/과부하/호스트 조회 실패는 총 3회, 구조·근거 검증 실패는 총 2회까지만 자동 시도한다. 실패가 이어져도 입력을 보존하고 사용자가 다시 응답을 받을 수 있게 한다.
- 생성 JSON Schema의 출처/답변 참조는 Pydantic 동적 enum이다. 서버가 ID를 실제 원문으로 해석하고, 도메인의 정확한 인용 검사를 다시 통과해야 채택한다. 요청과 원래 모델 응답은 변경하지 않는다. 구조 제약은 모델 해석의 사실성을 보장하지 않는다.
- `practice_feedback`은 사용자 복기 제출 후 질문·답변 인용·복기·기존 관찰/미확인 사항을 연결한 연습 제안이다. `score`/`feedback`/`assessments`의 미평가 정책은 유지한다.

검증 범위와 재현 절차는 [안정적인 로컬 면접](../../docs/tasks/2026-11-11-stable-interview.md)을 참고한다.

## 감독관 최종 피드백

면접 완료 후 회고를 제출하거나 `새 발견 없음으로 마치기`를 선택한 다음
`POST /api/interviews/{id}/feedback`으로 종합 피드백을 요청한다. 응답은 202와
`InterviewResult`이며 `final_feedback.status`가 `generating`인 동안 기존
`GET /api/interviews/{id}/result`로 조회한다. 완료 면접·확정 답변·제출한 회고가
없으면 409다. 생성 중이거나 이미 성공한 요청을 반복해도 추가 추론을 시작하지 않는다.

`final_feedback`의 상태는 `not_requested | generating | ready | error`다.
성공한 `content`에는 전체 종합 의견, 답변별 감독관 의견과 세 기준의 평가,
강점·보완점·다음 연습·미확인 범위가 있다. 각 평가와 연습 항목은 실제 답변의
질문 ID·제출 ID·원문 인용에 연결된다. 생성 스키마는 실제 답변 및 근거 ID의 enum을
사용하며 서버가 원문을 복원한다. 모든 답변을 정확히 한 번 평가하고 각 답변의
구체성·판단 근거·검증 방법을 빠짐없이 평가했는지 서버가 추가 검증한다.

이 평가의 `supported / partial / not_observed`는 답변에 설명된 정도다.
미언급을 능력 부족으로 확정하지 않는다. 기존 `score`, `feedback`, `assessments`,
채용 판정 정책은 유지하며 이 기능을 통해 합격·불합격을 만들지 않는다.

오류는 면접의 완료 상태와 답변을 유지한 채 `final_feedback.error`로 반환한다.
재시도 가능한 오류는 같은 POST로 다시 요청한다. 피드백 생성은 SQLite에 저장되며
서버 재시작 뒤 생성 중이던 작업은 재시도 가능한 오류로 연다. 자동 재추론하지 않는다.
요청과 응답은 export의 별도 `feedback_calls`에 보존해 면접 루프 `model_calls`와
구분한다. 실제 Ollama가 꺼져 있어도 결과와 원문을 열 수 있다.

생성에는 면접에 사용한 모델·참고 자료 수용량을 사용하고 사고 출력을 숨긴다.
종합 응답의 출력 상한은 기존 설정과 4,096토큰 중 큰 값이며 원문 자동 잘림을
허용하지 않는다. 모델이 출력 한도에 도달하면 부분 피드백을 성공으로 저장하지 않는다.
[구현·검증 기록](../../docs/tasks/2026-11-12-supervisor-feedback.md)을 참고한다.
