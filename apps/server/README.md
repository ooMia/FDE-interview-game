# Instructions

```sh
uv run uvicorn server.main:app --reload
```

## Windows Ollama 주소

`apps/server`에서 실행하면 `sean.local`을 OS 이름 해석기로 조회하고
`192.168.0.0/24`의 사용 가능한 IPv4 하나를 선택해 URL을 출력한다.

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

주소는 호출마다 다시 조회하며 고정 IP fallback은 없다. 같은 IP의 중복 응답은 합치고,
후보 없음·여러 후보·이름 해석 실패는 오류로 처리한다.
macOS에서는 `dns-sd -G v4 sean.local`로 원본 응답도 확인할 수 있다(Ctrl+C로 종료).
조회 자체는 Ollama 실행 여부를 검사하지 않는다.
실제 연결 증거는 [작업 기록](../../docs/tasks/2026-11-08-dynamic-windows-host.md)을 참고한다.
