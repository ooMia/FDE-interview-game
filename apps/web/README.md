# FDE 웹 클라이언트

React·TypeScript·Vite+ 기반 레이아웃 PoC다. 실행·검증 도구는 [루트 README](../../README.md)를 따른다.

## API 개발 연결

1. `apps/server`에서 `uv run --locked uvicorn server.main:app --reload --reload-dir src`로 BE를 실행한다.
2. `apps/web`에서 `vp install --frozen-lockfile`, `vp dev`를 실행한다.
3. Vite가 출력한 웹 주소에서 `/api/health`를 열어 `{"status":"ok"}`를 확인한다.

웹은 상대 경로 `/api`를 사용한다. 개발 프록시는 `vite.config.ts`에서 `http://127.0.0.1:8000`으로 전달하며 URL을 재작성하지 않는다. 별도 웹 환경변수나 개발 CORS 설정은 필요하지 않다. BE 주소가 바뀌면 프록시 target을 수정한다. 이 프록시는 개발 전용이다. 배포 시에는 동일 origin의 `/api` 라우팅을 별도로 구성해야 한다.

생성 요청용 프록시 제한은 330초다. 서버 예제의 전체 생성 제한 300초보다 길게 두어 서버의 504 오류를 전달한다. 서버 제한을 늘리면 프록시 제한도 여유 있게 조정한다. 실제 `apps/server/.env`에는 `FDE_OLLAMA_GENERATION_TIMEOUT_SECONDS=300`을 적용하고 BE를 재시작해야 한다. 예제 변경만으로 실행 중 서버 설정은 바뀌지 않는다. 루트 `.env`는 수정하지 않는다.

## API 모듈과 다음 단계

`src/features/experiment/api.ts`는 목록 조회·모델 상세·실험 생성만 호출한다. 타입은 같은 폴더의 `types.ts`에 두며 Python 계약이 정본이다. TypeScript 타입은 런타임 응답 검증을 수행하지 않는다. 상세 메타데이터는 확장 JSON으로 보존하며 누락된 기능 지원 여부를 추정하지 않는다.

`ApiRequestError`의 `status`·`body`로 API 오류와 FastAPI 422 detail을 확인한다. 네트워크 실패는 둘 다 null이다. 비 JSON HTTP 오류는 status를 보존하고 body는 null이다. 자동 재시도·브라우저 생성 timeout·모델 fallback은 없다. request_id는 호출자가 생성하고 전달한다. thinking 생성 옵션과 expose_thinking 표시는 별도 필드다. metrics의 시간 단위는 나노초다.

현재 화면은 이 모듈을 아직 호출하지 않는다. 준비·면접·결과·실험의 합성 화면과 B1–B4 배치는 유지하며, 다음 단계에서 실험 화면 상태·입력·결과를 연결한다.

## 검증

`apps/web`에서 실행한다. 테스트는 Vite+ 내장 `vite-plus/test`를 사용한다.

```sh
vp check
vp test
vp run build
```

API 모듈 테스트는 fetch 경계만 대체하며 Windows Ollama에 접속하지 않는다. 실제 연결은 개발 프록시를 통해 별도 확인한다.
