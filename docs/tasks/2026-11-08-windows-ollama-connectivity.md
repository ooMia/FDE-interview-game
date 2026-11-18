# 서버에서 Windows Ollama 접근 검증

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

`apps/server`의 Python 실행 환경에서 Windows Host가 노출한 Ollama HTTP Interface에 실제 요청을 보내 접근 가능하다는 증거를 확보한다.
로컬 가짜 응답이나 의존성 import 성공은 원격 접근의 증거로 취급하지 않는다.

## 완료 조건

- [x] 서버 Python 환경에서 HTTP 클라이언트를 실행할 수 있다.
- [x] 사용자가 지정한 Windows Ollama 주소에 실제 HTTP 요청이 도달한다.
- [x] `/api/version`과 `/api/tags`의 상태 코드 및 Ollama 응답 구조를 확인한다.
- [x] 검증 시각, 실행 위치, 요청 대상, 실제 결과와 검증 한계를 기록한다.

## 검증 결과

`apps/server`에서 실행:

```sh
UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked --no-sync python - <<'PY'
import sys, platform, httpx, server.main
print('python:', sys.version.split()[0])
print('platform:', platform.platform())
print('httpx:', httpx.__version__)
print('ASGI app:', server.main.app.title)
PY
```

실제 결과: Python `3.12.15`, macOS `27.0.1` arm64, httpx `0.28.1`, ASGI 앱 `FDE Interview API` 로드 성공. 기존 설치 환경을 사용했으며 의존성을 추가하지 않았다.
기본 uv 캐시 경로는 sandbox 쓰기 제한으로 실패하여 임시 캐시 경로를 지정했다.

### Windows 주소 수신 후 실제 요청

사용자가 지정한 대상: `http://192.168.0.105:11434`.
2026-11-08 04:52:53 KST에 `apps/server`의 동일 uv/Python 환경에서
`httpx.Client(base_url=..., timeout=10, trust_env=False)`로 순차 조회했다.
프록시 환경변수는 사용하지 않았고 모델 생성이나 설정 변경은 수행하지 않았다.

<!--prettier-ignore-->
| 경로 | 실제 결과 |
| --- | --- |
| `/api/version` | `httpx.ConnectTimeout: timed out` |
| `/api/tags` | `httpx.ConnectTimeout: timed out` |

최초 sandbox 내 요청은 `Operation not permitted`였다. 네트워크 접근을 허용한 sandbox 외부 재시도에서도 위 시간 초과가 발생했다. 검증 프로세스 종료 코드는 `1`이다.
HTTP 상태 코드나 본문을 받지 못했으므로 Windows Ollama 접근 성공은 입증되지 않았다.
시간 초과만으로 Ollama 미실행, localhost 전용 수신, 방화벽, 잘못된 IP, 네트워크 격리 중 원인을 확정할 수 없다.

### 진단 이력

### 방화벽 적용 후 재검증

사용자는 Ethernet 네트워크가 Private이며 방화벽 규칙이 Enabled=True, Profile=Private, Direction=Inbound, Action=Allow임을 보고했다.
2026-11-08 05:10:39 KST에 동일 Python 환경·대상·10초 timeout·프록시 미사용 조건으로 sandbox 밖에서 재검증했다.
`/api/version`, `/api/tags` 모두 `httpx.ConnectTimeout: timed out`, 프로세스 종료 코드 `1`이었다.
방화벽 설정만으로 연결이 해결되지는 않았다. 변경 후 실제 수신 주소는 아직 확인되지 않았다.
Windows의 현재 TCP 수신 주소와 `Invoke-RestMethod http://192.168.0.105:11434/api/version` 결과를 추가 요청했다.

사용자 제공 Windows 측 결과: `/api/version`은 `0.34.3`, TCP 11434의 수신 주소는 `127.0.0.1`, PID는 `22776`이다. Windows 로컬 Ollama 실행은 확인되었으나 현재 수신 주소로는 LAN 클라이언트를 수용하지 않는다. 방화벽·경로 문제가 추가로 존재하는지는 아직 알 수 없다.

이후 사용자는 TCP 11434 수신 프로세스가 없고 Windows LAN 주소 요청도 연결 거부됨을 보고했다. PowerShell에서 `$env:OLLAMA_HOST = "0.0.0.0:11434"` 설정 후 `ollama serve` 실행을 안내했으며, 사용자가 Windows와 macOS에서 버전 응답 성공을 보고했다.

### 최종 검증: 실제 연결 성공

2026-11-08 **05:13:54 KST** (`2026-11-07T20:13:54.600026+00:00`), 작업 디렉토리 `/Users/mia/Github/FDE/apps/server`에서 기존 uv 환경의 Python `3.12.15`와 httpx `0.28.1`로 실행했다. sandbox 밖에서 대상에 직접 연결했으며 프록시를 사용하지 않았다.

<!--prettier-ignore-->
| 요청 | 상태 | 확인한 응답 |
| --- | --- | --- |
| `GET http://192.168.0.105:11434/api/version` | 200 | `{"version":"0.34.3"}` |
| `GET http://192.168.0.105:11434/api/tags` | 200 | `models` 배열, 설치 모델 5개 |

모델 목록: `gemma4:e4b-it-q4_K_M`, `qwen3.5:4b-q4_K_M`, `qwen3.5:9b-q4_K_M`, `hf.co/LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct-GGUF:Q4_K_M`, `gemma4:latest`.
두 응답의 HTTP 200 및 version 문자열/models 배열 타입을 검사한 검증 프로세스는 종료 코드 `0`이었다.

재현 명령 (`apps/server`에서 실행):

```sh
UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked --no-sync python - <<'PY'
import httpx
with httpx.Client(base_url="http://192.168.0.105:11434", timeout=10, trust_env=False) as client:
    for path, key, expected in (("/api/version", "version", str), ("/api/tags", "models", list)):
        response = client.get(path)
        response.raise_for_status()
        body = response.json()
        assert response.status_code == 200 and isinstance(body[key], expected)
        print(path, response.status_code, body)
PY
```

## 인계

- 목표 달성: 서버 Python 실행 환경에서 Windows Ollama HTTP Interface에 실제 접근 가능함을 확인했다.
- 이 증거는 해당 시점의 LAN 연결과 메타데이터 조회를 입증한다. FastAPI 라우터와의 연동, 모델 생성·추론, GPU 사용, 재부팅 후 자동 실행은 검증하지 않았다.
- 앱 코드·의존성·사용자 설정은 변경하지 않았다. 기존 다른 작업의 변경은 유지했다.
