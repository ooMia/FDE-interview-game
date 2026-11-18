# Windows Ollama 주소를 동적으로 결정한다

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 결정

`dns-sd -G v4 sean.local`에 나타나는 주소 중 `192.168.0.0/24`의 사용 가능한 IPv4를 Windows 주소로 선택한다.
서버에서는 외부 CLI 출력을 파싱하지 않고 Python `socket.getaddrinfo`로 같은 OS 이름 해석을 이용한다.
`server.ollama_host.resolve_windows_ollama_url()`은 호출마다 조회하며 주소를 저장하지 않는다.
같은 주소의 중복 응답은 합치고, 대역 내 후보가 없거나 둘 이상이면 RuntimeError로 실패한다. 네트워크·브로드캐스트 주소는 제외한다.
공인 IP나 과거의 고정 IP로 fallback하지 않는다. 이름 해석 timeout은 OS 정책을 따르고 HTTP timeout은 호출자가 설정한다.

## 완료 조건과 증거

- [x] 실제 dns-sd 결과 확인: `218.38.137.27`, `192.168.0.105` 동시 반환.
- [x] 서버 모듈이 대역 내 주소를 동적으로 선택: `http://192.168.0.105:11434`.
- [x] 동적 선택 결과로 실제 Ollama HTTP 접근 확인.
- [x] 주소 변경·중복 응답·대역 외 응답·후보 없음·다중 후보·DNS 실패 테스트 통과.

2026-11-08 05:18:11 KST (`2026-11-07T20:18:11.929443+00:00`), `apps/server`에서 `uv run --locked --no-sync python`으로 검증했다.
기존 Python 3.12.15/httpx 환경을 사용했으며 sandbox 밖에서 `trust_env=False`, HTTP timeout 10초로 실제 요청했다.

<!--prettier-ignore-->
| 요청 | 결과 |
| --- | --- |
| 동적 URL + `/api/version` | HTTP 200, version `0.34.3` |
| 동적 URL + `/api/tags` | HTTP 200, models 배열 5개 |

`UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked --no-sync pytest -q`: 8 passed.
테스트를 먼저 추가하여 모듈 미구현 오류를 확인한 후 구현했다. 실제 연결 검증은 가짜 DNS 응답을 사용하지 않았다.

## 인계

새 모듈은 CLI와 Python 함수로 사용할 수 있다. 아직 Ollama를 호출하는 FastAPI 라우터가 없으므로 향후 HTTP 클라이언트 구성 시 이 함수를 사용한다.
모델 추론 및 DNS 변경 직후의 OS 캐시 만료 시간은 검증 범위 밖이다.

## 2026-11-08 주소 탐색 보정

초기 구현의 `getaddrinfo` 단발성 조회는 dns-sd의 뒤늦은 LAN 응답을 놓칠 수 있음이 재현되었다. 현재 macOS 구현은 dns-sd 응답을 5초 관찰하여 선택한다. 위 초기 설계의 “같은 OS 이름 해석”이라는 가정은 대체되었다. [재현·수정 및 실제 Windows 응답 검증](2026-11-08-ollama-types.md#실제-windows-응답-재검증과-실패-분류)을 따른다.

## 현재 구현의 정본

초기 `getaddrinfo`·`dns-sd` 방식은 모두 교체되었다. 현재 동작과 검증 근거는 [Python mDNS 전환 기록](2026-11-08-ollama-types.md#os-명령-없는-mdns-조회로-대체)을 따른다. 위 기록은 당시의 구현과 검증 이력이다.
