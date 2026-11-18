# Ollama 요청·응답 타입을 정의한다

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

기존 Ollama 호출 인터페이스 조사에 따라 실제 import 가능한 요청·응답 타입과 구조화 출력 검증을 작성한다. 공식 SDK 공개 타입을 재사용한다. 네트워크 호출·세션 저장·FastAPI 라우터 구현은 이번 범위 밖이다.

## 근거와 결정

- Context7 `/ollama/ollama-python` 및 설치 SDK의 실제 public export를 확인했다.
- `ollama==0.6.3`을 uv로 추가했다. `Message`, `Options`, `ChatResponse`, `ListResponse`, `ShowResponse`, `ProcessResponse`는 공식 공개 타입을 사용한다.
- `ChatRequest`는 SDK top-level 공개 export가 아니므로 private `_types`를 import하지 않고 앱 계약을 정의한다.
- 앱 요청은 Pydantic strict/extra-forbid, 생성 옵션은 SDK Options 확장과 JSON-only experimental 필드를 사용한다.
- `num_predict`는 앱의 bounded 생성 정책으로 양의 정수만 받는다. SDK 자체는 더 넓은 값 범위를 지원할 수 있다.
- 최종 content는 호출자가 선택한 Pydantic 모델로 strict 검증한다. thinking은 별도 필드다.

## 완료 조건과 결과

- [x] 모델/시스템/생성 설정, 세션 생성·변경·초기화·취소·종료, 사용자 요청 타입 정의.
- [x] 공식 chat/모델 조회 응답 재사용, 구조화 결과·오류·stream 이벤트 타입 정의.
- [x] 요청 조립 및 완료 응답 검사/구조화 content 검증 함수 제공.
- [x] JSON round-trip, JSON Schema 생성, SDK chat 인자 호환성 검증.
- [x] 잘못된 설정·미완료·잘린 출력·tool call·잘못된 JSON/schema·지표 타입 거부 검증.

## 검증 결과

`apps/server`에서 `UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked --no-sync pytest -q`: **32 passed** (기존 resolver 테스트 8개 포함).
새 모듈 추가 전 테스트의 ModuleNotFoundError를 확인하고 구현했다. 이후 generic stream alias 및 SDK show의 model_info 필수 조건 문제를 발견해 수정하고 전체 재검증했다.
실제 메타데이터 응답 검증도 시도했으나 `sean.local`의 `192.168.0.0/24` 후보가 0개여서 HTTP 요청 전에 종료되었다. 따라서 SDK 타입의 현재 Windows 응답 호환성은 이번 작업에서 실측하지 못했다. 고정 IP fallback은 하지 않았다. 실제 모델 추론이나 Windows 상태 변경은 수행하지 않았다. JSON Schema는 런타임 모델에서 생성하며 정적 사본은 추가하지 않았다.

## 인계

- 구현 정본: [ollama_types.py](../../apps/server/src/server/ollama_types.py)
- 사용법: [서버 README](../../apps/server/README.md#ollama-요청응답-타입)
- 응답 스키마 registry와 세션 실행 계층은 후속 구현이다. 타입 정의만으로 이력 격리·취소·idempotency가 구현되었다고 해석하지 않는다.

## 실제 Windows 응답 재검증과 실패 분류

2026-11-08 05:58:17 KST에 원인을 재현했다. Python 단발성 `getaddrinfo`는 `218.38.137.27`만 반환했다. 같은 프로세스에서 `dns-sd -G v4 sean.local`을 관찰하자 약 0.4초 후 `192.168.0.105` Add 이벤트를 받았으며, 그 이후 getaddrinfo도 LAN 주소를 반환했다. 진단 목적으로만 기존 IP에 보낸 `/api/version`은 HTTP 200이었다. 제품 resolver의 고정 IP fallback은 추가하지 않았다.

따라서 이전의 “실제 응답 검증 미완료”는 사실이나, 원격 서버가 응답하지 않았다는 근거는 아니었다. 원인은 단발성 OS resolver와 지속 mDNS 관찰을 동등하게 취급한 테스트·주소 탐색 구현이었다. 해당 차이를 재현하는 테스트가 기존 구현에서 실패하는 것을 확인한 뒤 수정했다.

macOS resolver는 이제 기본 5초 `dns-sd` Add/Rmv 관찰 결과에서 활성 LAN 후보를 선택한다. 자식 프로세스는 subprocess timeout 시 종료·회수된다. 후보 없음·여러 후보·탐색 명령 오류를 코드로 구분하고, probe는 연결·HTTP·JSON·스키마 검증을 별도 단계로 보고한다.

2026-11-08 **06:00:17 KST** (`2026-11-07T21:00:17.623209+00:00`), `apps/server`에서 실행:

```sh
UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked --no-sync python -m server.ollama_probe
```

네트워크 접근이 허용된 실행에서, 동적 선택한 `http://192.168.0.105:11434`로 실제 검증한 결과:

<!--prettier-ignore-->
| 경로 | HTTP | 실제 타입 검증 |
| --- | --- | --- |
| `/api/version` | 200 | VersionResponse 통과, `0.34.3` |
| `/api/tags` | 200 | ListResponse 통과, 모델 5개 |
| `/api/ps` | 200 | ProcessResponse 통과, 로드된 모델 0개 |
| `/api/show` (gemma4:e4b-it-q4_K_M) | 200 | ShowResponse 통과 |

`http_attempted=true`, 모든 check의 stage=`validated`, code=`ok`, success=true, 프로세스 종료 코드 0.
로드 모델 0개는 Ollama 서버 중단을 의미하지 않는다. 이번 실제 검증은 메타데이터 응답에 한정되며 모델 생성·구조화 답변 추론은 실행하지 않았다.

실패 경계·mDNS 지연 응답 회귀 테스트를 포함한 서버 전체 테스트: **47 passed**.
자세한 실패별 의미와 재현 명령은 [서버 README](../../apps/server/README.md#windows-응답-단계별-검증)를 정본으로 따른다.

## OS 명령 없는 mDNS 조회로 대체

사용자 요구에 따라 `dns-sd` 실행과 OS별 resolver 분기를 제거하고 `zeroconf==0.154.0`을 uv 의존성으로 추가했다. 공개 `AddressResolverIPv4`, `Zeroconf`, `IPVersion.V4Only`를 사용한다. 대상은 기존과 같은 `sean.local.`이며 `192.168.0.0/24`의 사용 가능한 IPv4 하나만 선택한다. 서비스 광고 등록이나 OS Bonjour CLI 설치가 필요하지 않다.

공식 예제는 호스트 이름을 직접 질의하고 timeout을 **밀리초**로 넘긴다. 구현은 기존 초 단위 인자를 1000배하여 전달한다. `observation_seconds`라는 공개 인자는 호환성을 위해 유지했지만 현재 의미는 최대 조회 timeout이다. 응답 시 일찍 끝날 수 있다.

근거: [python-zeroconf 공식 호스트 조회 예제](https://github.com/python-zeroconf/python-zeroconf/blob/master/examples/resolve_address.py), [공개 라이브러리 소스](https://github.com/python-zeroconf/python-zeroconf/blob/master/src/zeroconf/_services/info.py). Context7 `/python-zeroconf/python-zeroconf`와 설치본의 공개 export를 확인했다.

OS 명령·시스템 DNS 호출을 금지하는 회귀 테스트가 이전 구현에서 실패함을 확인한 후 교체했다. 중복 제거·재조회·주소 없음·다중 주소·timeout·소켓 권한 오류·자원 정리를 검증했다.

2026-11-08 **06:09:34 KST** (`2026-11-07T21:09:34.424887+00:00`)에 같은 `python -m server.ollama_probe`를 실행했다. Python mDNS만으로 `192.168.0.105`를 동적 선택했고 version/tags/ps/show 네 경로 모두 HTTP 200, 타입 검증 통과, 종료 코드 0이었다. 서버 전체 테스트 **50 passed**.

이는 macOS 클라이언트 → Windows Ollama의 실제 증거다. 동일 공개 API로 Windows/Linux 클라이언트에서도 실행 가능한 구현이지만 해당 OS 실기를 수행했다고 주장하지 않는다. mDNS multicast가 전달되지 않는 네트워크나 컨테이너의 발견은 별도 조건이다. 모델 추론은 수행하지 않았다.
