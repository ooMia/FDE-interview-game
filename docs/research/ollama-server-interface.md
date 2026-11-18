# Ollama 서버 호출 인터페이스 조사와 계약

- 조사일: 2026-11-08 (KST)
- 상태: 구현을 위한 제안. 아래 Python 선언은 호출 계약이며 실행 가능한 구현이나 FastAPI 라우터가 아니다.
- 조사 도구: Context7 `/ollama/ollama`, 공식 REST 문서·소스 교차 확인.
- 현재 구현: [`resolve_windows_ollama_url`](../../apps/server/src/server/ollama_host.py), 연결 검증 및 [`ollama_types.py`](../../apps/server/src/server/ollama_types.py)의 요청·응답 타입과 조립/검증 함수가 존재한다. 세션·추론 실행 계층은 아직 없다.
- 관련 방향: [제품 계획](../product-plan.md), [구조](../architecture.md). 초기 실험에서는 호출자가 모델·프롬프트·설정을 제어한다.

## 결론과 네 가지 요구사항

Ollama Native REST의 `/api/chat`을 기본 추론 인터페이스로 사용한다. 이미 설치한 httpx와 Pydantic으로 구현할 수 있으며 SDK 추가는 필수가 아니다. 외부 호출자는 Ollama의 전역 설정을 수정하는 대신 서버의 세션 설정을 변경하고 다음 요청에서 전달한다.

<!--prettier-ignore-->
| 요구 | 서버 호출 제안 | Ollama에 전달하는 값 | 책임 |
| --- | --- | --- | --- |
| 모델·모델 설정 변경 | `configure(session_id, config, history_policy=...)` | 다음 chat의 `model`, `options`, `think`, `keep_alive` | 세션별 전체 설정 교체, 변경 버전 기록 |
| 시스템 프롬프트 설정 | 위 `config.system_prompt` | `messages[0] = {role: system, content: ...}` | 원문 보존, 이력 앞에 시스템 메시지 한 개 구성 |
| context 유지 사용자 입력 → 구조화 응답 | `prompt(session_id, text, response_type, request_id=...)` | 시스템 + 확정 이력 + 새 user, `format` JSON Schema | 응답 검증 후 user/assistant 쌍 확정 |
| context 초기화 | `reset_context(session_id)` | 다음 요청에서 과거 이력 제외 | 설정·시스템 프롬프트 유지, 대화 이력 제거 |

`messages`가 chat history이며 `format`은 JSON 또는 JSON Schema를 받는다. 요청마다 모델·생성 옵션을 지정할 수 있다. 서버의 session_id는 앱이 발급하는 식별자이며 Ollama에 세션 생성·수정·삭제 요청으로 전달하지 않는다. [공식 chat 계약](https://docs.ollama.com/api/chat)

## context의 의미와 상태 소유권

여기서 context는 세션의 `system_prompt + messages`다. `num_ctx`는 모델의 토큰 창 크기, `keep_alive`는 메모리 상주 시간이다. 이 셋을 다른 설정으로 취급한다. `/api/generate`의 토큰 `context`를 `/api/chat` 이력과 섞지 않는다. chat에는 conversation history를 직접 제공한다. [chat](https://docs.ollama.com/api/chat), [generate와 context](https://github.com/ollama/ollama/blob/main/docs/api.md), [상주 시간](https://docs.ollama.com/faq#how-do-i-keep-a-model-loaded-in-memory-or-make-it-unload-immediately)

아래는 프로젝트를 위한 상태 정책 제안이다.

- 세션마다 현재 설정, 설정 revision, context generation, 확정된 user/assistant 이력, 처리 중 요청 하나를 소유한다. 전역 가변 모델·시스템 프롬프트를 공유하지 않는다.
- 새 세션은 이력이 없다. `reset_context`는 설정·시스템 프롬프트를 유지하면서 이력을 비우고 generation을 증가시킨다. 앱의 평가 점수·진행 시간 초기화는 별도 면접 기능의 책임이다.
- `configure`는 부분 병합보다 검증된 전체 설정 교체를 사용한다. 호출자가 `keep` 또는 `reset`을 명시한다. `keep`은 새 모델/시스템 아래 과거 답변을 계속 사용하는 실험이며 과거 답변을 새 설정으로 재평가하지 않는다. 실제 면접에서는 설정 고정 또는 reset을 권장하되 연구 인터페이스에서 이를 금지하지 않는다.
- 추론 중 configure/reset은 해당 요청을 무효화하고 취소를 시도한다. 늦은 결과는 generation/revision을 비교해 폐기한다. 새 턴의 결과나 점수를 덮어쓰지 않는다.
- 이력의 원문과 당시 모델·프롬프트·설정은 실행 기록에 보존한다. reset은 다음 추론의 context 제거이며 저장 기록 삭제 요청이 아니다. 저장 기록 삭제는 별도 개인정보 기능이다.
- MVP 저장소 구현은 선택 사항이다. 메모리 세션으로 시작하면 서버 재시작 시 사라진다고 명시한다. 이후 영속 저장을 붙여도 이 계약은 유지한다.

## Python 호출 계약 제안

요청·응답 형식의 구현 정본은 [`server.ollama_types`](../../apps/server/src/server/ollama_types.py)다. 공식 오픈소스 `ollama` SDK의 공개 타입을 재사용하며 세션·요청·구조화 결과는 Pydantic으로 정의했다. 사용 예제는 [서버 README](../../apps/server/README.md#ollama-요청응답-타입), 검증은 [타입 작업 기록](../tasks/2026-11-08-ollama-types.md)을 따른다.

<!--prettier-ignore-->
| 작업 | 요청 body 타입 | 응답 타입 |
| --- | --- | --- |
| 세션 생성 | `CreateSessionRequest` | `SessionView` |
| 설정 변경 | `ConfigureSessionRequest` (`history_policy` 필수) | `SessionView` |
| 사용자 prompting | `PromptRequest` (`response_schema_id` 포함) | `StructuredResult[T]` |
| context 초기화 | `ResetContextRequest` | `SessionView` |
| 취소 | `CancelRequest` | `SessionView` |
| 세션 종료 | `CloseSessionRequest` | 이후 라우터에서 상태 코드 정의 |
| Ollama chat wire | `ChatRequest` | SDK `ChatResponse` → `ParsedResponse[T]` |
| 모델 상세 | `ModelRequest` | SDK `ShowResponse` |
| 설치/실행 모델 조회 | body 없음 | SDK `ListResponse`/`ProcessResponse` |
| 버전 | body 없음 | `VersionResponse` |
| 실패/stream | — | `ErrorResponse`, `StreamEvent[T]` |

현재 요청 body에서 configure/prompt/cancel의 session_id는 호출 인자 또는 라우트 경로에서 받고, reset/close 타입은 session_id를 포함한다. FastAPI 라우트와 HTTP 상태 코드 매핑은 후속 구현 때 일관된 경로 규칙으로 확정한다. `response_schema_id`는 서버 registry에서 Python Pydantic 타입으로 해석할 식별자이며 registry는 아직 구현하지 않았다.

- `create_session/configure/reset/close`는 앱 내부 상태 조작이다. `create_session`은 모델 존재·기능 검증을 할 수 있지만 자동 설치·추론을 의미하지 않는다.
- `close_session`은 실행 취소 및 활성 세션 제거다. 공유 Ollama 모델을 자동 unload하지 않는다.
- 서비스 구현은 서버 lifespan에서 생성·종료한다. base URL은 기존 resolver를 연결 생성/재연결 시 사용한다. 동기 DNS 조회는 async 이벤트 루프 밖에서 실행한다. 다른 컨테이너 환경은 URL 제공자를 교체할 수 있게 두며 `sean.local` 접근을 보장한다고 가정하지 않는다.
- 초기 클라이언트는 `httpx.AsyncClient`를 재사용하고 명시적인 connect/read/pool timeout 및 전체 요청 deadline을 둔다. URL 변경 후 재연결하더라도 실패한 생성 요청을 몰래 다시 보내지 않는다.
- 웹 공개 라우터와 JSON wire schema는 이 Python 계약을 바탕으로 별도 정의한다. 임의 Python 타입인 `response_type`을 브라우저 입력으로 받지 않는다. 서버가 버전 있는 허용 응답 타입을 선택한다.

### 설정의 범위

`options`는 초기 실험 권한을 위해 JSON object로 전달하되 타입·크기·JSON 유효성을 검사하고 원문을 기록한다. 알려진 필드는 명시적으로 검사한다: `temperature` 유한한 0 이상 수, `num_ctx`/`num_predict` 양의 정수, `seed` 정수, `stop` 문자열 배열 등. 이 범위는 앱 정책이며 Ollama 전체 허용 범위를 그대로 나타내지 않는다. 미지원 옵션이 반드시 오류로 거부된다고 가정하지 않는다.

생성 파라미터 예시는 `temperature`, `top_p`, `top_k`, `min_p`, `seed`, `repeat_penalty`, `num_predict`, `num_ctx`다. 모델 크기·양자화 변경은 일반 옵션이 아니라 별도 설치 모델을 선택하는 것으로 다룬다. Host의 GPU·동시 실행·환경변수는 요청별 생성 설정과 구분한다. [Modelfile parameter 문서](https://docs.ollama.com/modelfile#valid-parameters-and-values), [API options 예시](https://github.com/ollama/ollama/blob/main/docs/api.md)

페르소나마다 `/api/create`로 모델을 새로 만들 필요는 없다. 요청의 system/messages/options를 우선한다. 고정된 기본 설정을 가진 파생 모델 제작, pull/copy/delete는 별도 모델 관리 작업으로 남긴다. [모델 생성](https://github.com/ollama/ollama/blob/main/docs/api.md#create-a-model), [Modelfile SYSTEM](https://docs.ollama.com/modelfile#system)

## 실제 요청과 구조화 응답 처리

아래는 wire payload 예시이며 추론을 실행한 결과가 아니다. API의 `format`과 동일한 Pydantic 타입으로 결과를 다시 검증한다. assistant `content`는 JSON object가 아니라 JSON 문자열이다. JSON 형식 적합성과 평가의 사실 정확성은 별개다. [공식 structured outputs와 Pydantic 예제](https://docs.ollama.com/capabilities/structured-outputs)

```python
class Reply(BaseModel):
    # 실제 제품의 질문·평가 schema는 별도 설계한다.
    model_config = {"extra": "forbid", "strict": True}
    reply: str


payload = {
    "model": config.model,
    "messages": [
        {"role": "system", "content": config.system_prompt},
        *committed_messages,
        {"role": "user", "content": text},
    ],
    "options": config.options,
    "format": Reply.model_json_schema(),
    "stream": False,
    "keep_alive": config.keep_alive,
}
if config.think is not None:
    payload["think"] = config.think
# POST /api/chat → HTTP/응답 envelope 검사 → 아래 검증
value = Reply.model_validate_json(body["message"]["content"])
```

서버 처리 순서 제안:

1. session/request_id 확인, 한 세션 한 요청 보장, 설정·generation·이력 snapshot 생성.
2. 구조화 출력 지시를 서버가 조립한 system 또는 별도 지시문에 포함한다. 사용자 입력 원문을 수정해 저장하지 않는다.
3. POST, HTTP 오류·`error` 필드·완료 envelope 검사. assistant role, `done=true`, `content` 문자열을 확인한다. `done_reason=length`는 잘린 생성으로 실패 처리하고 알 수 없는 종료 이유도 성공으로 간주하지 않는다.
4. 최종 `message.content`만 Pydantic 검증한다. thinking/tool_calls를 JSON content와 합치지 않는다. 지원하지 않는 tool_calls 응답은 실패다.
5. 현재 generation/revision과 일치할 때만 user/assistant 쌍을 원자적으로 확정한다. 최종 raw content를 그대로 이력에 보존한다. 점수·종료 전환은 면접 도메인이 검증 후 처리한다.
6. timeout, 취소, JSON/schema 실패는 이력을 바꾸지 않는다. 진단 기록과 실패 요청은 확정 대화 이력과 구분한다.

### 사고 생성과 표시

`think`는 모델 생성 옵션, `expose_thinking`은 사용자 표시 선택이다. 둘을 분리한다. 사고를 숨기는 것은 사고 계산을 끄는 것과 다르다. 최신 공식 문서의 `/api/show`에는 모델별 `thinking.values/default` 발견 방식이 있지만 설치 버전에서 제공되는지는 별도 확인해야 한다. 없으면 미지원이 아니라 미확인으로 표시한다. [thinking 공식 문서](https://docs.ollama.com/capabilities/thinking)

`thinking`은 답변·평가 JSON과 별도 반환하고, 선택적 원문 실험 패널에서만 노출한다. 이력에 다시 넣을 사고 필드는 모델별 대화 예제를 검증한 뒤 결정한다. 공통 이력은 user/assistant content만으로 시작한다. 공식 streaming 예시는 사고 필드를 따로 누적하여 다음 assistant 메시지에 전달하므로, 모델별 재전송 정책을 수용 테스트에 포함한다. [공식 streaming 예제](https://github.com/ollama/ollama/blob/main/docs/capabilities/streaming.mdx)

사고 원문·프롬프트·답변의 상시 서버 로그 출력은 피하고 사용자가 선택한 실행 기록 정책을 따른다.

## 추가 기능 검수

<!--prettier-ignore-->
| 기능 | MVP 필요성 | 호출/처리 제안 |
| --- | --- | --- |
| 설치 모델 목록·digest | 필수 | `GET /api/tags`, 선택 화면·실행 기록 |
| 모델 기능·기본 설정 확인 | 필수 | `POST /api/show`, completion/thinking 및 metadata 확인 |
| 버전·연결 상태 | 필수 | `GET /api/version`, DNS/접속/HTTP 오류 구분 |
| 요청 취소·전체 deadline | 필수 | 앱 cancel + HTTP 요청 취소, 늦은 결과 폐기 |
| 중복 방지·세션 격리 | 필수 | request_id ledger, 세션별 한 요청, generation 검사 |
| context 길이 관리 | 필수 | `num_ctx`·입력 크기 제한·토큰 지표, 초과 시 명시 실패 또는 사용자 선택 요약/reset |
| streaming | 후속 통합 필수 | 제품 계획의 streaming 요구 유지. 최초 structured 검증은 non-stream, 다음 단계에 event 계약 추가 |
| 실행 모델·VRAM 확인 | 진단에 유용 | `GET /api/ps`, 표시값은 측정이지 추론 성공 증거가 아님 |
| preload/unload | 선택 관리 기능 | 빈 messages로 load, `keep_alive=0`으로 unload; context reset과 별도 |
| pull/create/copy/delete | 초기 호출 인터페이스 밖 | 모델 운영·설치 관리 권한으로 분리 |
| embeddings/tools/vision/audio | 현 텍스트 MVP에 불필요 | 필요 기능이 생길 때 별도 계약 |

모델 목록과 실행 모델은 다른 조회다. show는 설치 모델 상세를 조회한다. [tags](https://docs.ollama.com/api/tags), [ps](https://docs.ollama.com/api/ps), [show API 원문](https://github.com/ollama/ollama/blob/main/docs/api.md#show-model-information)

로드/언로드는 모델의 메모리 수명에 관한 조작이다. 공유 호스트에서 unload하면 다른 세션도 영향을 받을 수 있으므로 reset/close의 부수 효과로 묶지 않는다. [keep_alive](https://docs.ollama.com/faq#how-do-i-keep-a-model-loaded-in-memory-or-make-it-unload-immediately)

### 실패·동시성·streaming 계약

아래는 앱 정책 제안이며 Ollama의 보장이라고 해석하지 않는다.

- 오류를 `host_resolution`, `connection`, `timeout`, `model_missing`, `unsupported_setting`, `upstream_error`, `overloaded`, `invalid_output`, `context_limit`, `busy`, `cancelled`, `stale_result`로 구분한다. 원인 불명 HTTP 400을 모두 unsupported_setting으로 분류하지 않는다.
- 같은 request_id+동일 session/generation/입력/schema/config는 처리 중이면 같은 작업 상태를, 완료했으면 기존 결과를 돌려준다. 같은 ID의 다른 요청은 충돌로 거부한다. reset 이후 옛 ID를 재사용하지 않는다.
- Ollama가 앱 request_id에 대한 exactly-once를 제공한다고 가정하지 않는다. 네트워크 timeout이면 원격 계산 종료 여부는 불명일 수 있다. 동일 결과의 이중 반영을 앱에서 차단한다.
- 자동 재시도는 transport에 숨기지 않는다. 제품의 한 번 재시도 정책은 면접 실행 계층에서 deadline 안에 새 attempt를 기록하며 적용한다. 검증 전 점수·질문 수 변경은 없다.
- Ollama FAQ는 과부하 503과 `OLLAMA_MAX_QUEUE`, 병렬 context 메모리 증가를 설명한다. 503은 overload로 분류하고 자동 무제한 재시도를 피한다. [공식 FAQ](https://github.com/ollama/ollama/blob/main/docs/faq.mdx)
- 세션별 lock은 순서를 보장하고 호스트별 queue/semaphore는 GPU 동시 사용을 제한한다. context 길이와 병렬 요청은 함께 메모리를 사용하므로 수치 기본값은 Windows 실측 후 정한다.
- streaming 후속 인터페이스는 `thinking_delta`, `content_delta`, `completed`, `failed`를 구분하고 session/request/generation을 포함한다. 중간 content는 완성된 JSON이 아니므로 파싱·평가하지 않는다. `completed` 때 전체 검증 후 확정한다.
- stream은 HTTP 200으로 시작해도 중간 `error`가 올 수 있다. 연결 종료만으로 성공 처리하지 않는다. 클라이언트 연결 취소가 원격 GPU 계산 즉시 중단을 보장한다고 문서화하지 않는다. [Ollama 오류 계약](https://docs.ollama.com/api/errors)
- context 초과 시 오래된 면접 근거를 조용히 제거하지 않는다. 최신 소스의 truncate/shift 필드는 설치 버전 호환성이 입증되기 전 사용하지 않는다. 문자 수는 토큰 수와 같지 않다. [context 설정](https://docs.ollama.com/context-length), [응답 토큰 지표](https://docs.ollama.com/api/chat)

## 구현 전 검증 항목

현재 호스트에서 확인된 것은 Ollama `0.34.3`, version/tags 응답 및 `gemma4:e4b-it-q4_K_M` 설치다. 이 문서의 최신 main 문서와 호스트 버전은 동일하지 않다. 새 필드·옵션을 모두 사용할 수 있다고 주장하지 않는다. [기존 동적 연결 검증](../tasks/2026-11-08-dynamic-windows-host.md)

1. 가짜 HTTP 서버: 모델/설정 전달, system 선두 유지, 두 턴 이력, keep/reset 변경, 세션 분리, schema 실패 시 원자성 검증.
2. 동시성: 중복 request_id, 취소/reset 후 지연 응답, 전체 deadline, 한 세션 중복 호출 검증.
3. 실제 Windows: show의 capability/thinking metadata 확인, 합성 두 턴 기억 → reset 후 비기억, 구조화 출력 타입 검증, think on/off 지원 여부 측정.
4. 실제 Windows: num_ctx/num_predict/지연/VRAM/토큰 지표, 초과·모델 없음·중단·재연결 검증. 모델 원문이나 필드 존재만으로 기능 수용 테스트를 대신하지 않는다.
5. streaming 추가 시 NDJSON 분할·중간 error·최종 JSON 검증·취소 경합을 별도 확인한다.

초기 조사는 호출 계약 작성 범위였다. 후속으로 요청·응답 타입과 조립/검증 함수를 구현했다. 원격 생성·모델 설정 변경·세션 실행·FastAPI 연동은 수행하지 않았다.
