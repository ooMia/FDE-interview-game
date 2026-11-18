# 실험 화면 API 연결 1단계 — 호출과 개발 연결

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

[PLAN.md](../../PLAN.md)의 웹 연결 1단계만 구현한다. 기존 화면은 유지하고 목록·상세·실험 호출 모듈, 최소 타입, 개발 프록시, 예제 생성 제한 및 사용 안내를 준비한다. 화면 상태·폼·버튼 연결은 다음 단계다.

## 근거와 결정

- Python 계약 `apps/server/src/server/ollama_types.py`와 HTTP 오류 계약이 정본이다. 확장 모델 메타데이터는 JSON으로 보존한다. TS는 런타임 검증기가 아니다.
- 상대 경로 `/api`, Vite target `http://127.0.0.1:8000`, timeout·proxyTimeout 330초. 배포 라우팅은 별도다.
- 예제 생성 제한 300초: 이전 120초 timeout과 147.105초 첫 성공을 반영한 임시 기본값이며 cold/warm·thinking별 제한을 만들지 않는다. 실제 `.env`·Windows 설정은 변경하지 않았다.
- API 오류 JSON·422 detail을 유지한다. 비 JSON HTTP 실패는 상태만, 네트워크·본문 수신 단절은 status/body null로 분류한다. 자동 재시도는 없다.
- 기존 main 작업 트리가 깨끗함을 확인하고 `feat/web-api-foundation` 로컬 브랜치에서 수행했다. 커밋·푸시는 수행하지 않았다.

## 완료 조건

- [x] 다음 UI 구현에서 가져다 쓸 목록·상세·실험 호출 모듈과 타입 제공.
- [x] 프록시를 통한 실제 목록·상세·합성 JSON 생성 성공.
- [x] 실패 응답·네트워크 단절·전송 계약 자동 검증.
- [x] 예제 제한 변경 및 실제 설정 적용·서버 재시작 안내.

## 작업 순서

1. API 모듈 테스트를 작성하고 모듈 미존재로 수집 실패를 확인했다. 이후 구현했다. 본문 수신 단절 테스트는 TypeError 직접 노출로 실제 assertion 실패를 확인한 뒤 네트워크 오류 변환을 보완했다.
2. fetch 기반 API·타입과 개발 프록시, 서버 예제를 추가했다.
3. 자동 검증과 실제 Vite→BE→Windows Ollama 검증 후 실행 문서·계획·구조 문서를 갱신했다.

## 검증 결과

<!--prettier-ignore-->
| 디렉토리 | 명령 또는 시나리오 | 결과·증거 |
| --- | --- | --- |
| apps/web | `vp install` | lockfile 변경 없이 최신 상태 |
| apps/web | `vp check` | 경고·lint·타입 오류 없음 |
| apps/web | `vp test` | 7개 통과. 상대 경로·JSON 모델명/envelope·오류 404/503/504·422·비 JSON 오류·네트워크/본문 단절, 자동 재시도 없음 |
| apps/web | `vp run build` | TypeScript·production build 성공 |
| apps/server | `UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked pytest -q` | 193개 통과 |
| apps/server | `uv run --locked pyright`, `uv run --locked ruff check .` (같은 임시 cache 사용) | 0 오류·경고, Ruff 통과 |
| 루트 | `git diff --check` | 통과 |
| 실제 로컬 BE | `/api/health` | 200, status=ok |
| 임시 Vite 5178 | `/api/models`, `/api/models/show` | 설치 모델 5개, gemma4:e4b-it-q4_K_M 상세 capabilities 확인 |
| 임시 Vite 5178 | `/api/experiments/chat` | HTTP 200, 22.613683초. request_id=step1-proxy-synthetic, value={"reply":"hello"}, thinking=null, raw message에 thinking 없음 |

실기는 구동 중인 BE와 Windows 모델을 실제 호출했다. 합성 user 메시지·reply object 스키마·think=false·expose_thinking=false를 사용했다. 요청·응답 임시 파일은 `/private/tmp/fde-step1-*`에 두며 저장소에 원문 사고·실제 개인정보를 남기지 않았다. 실제 BE의 생성 제한 값을 읽거나 수정하지 않았으므로 300초 적용 여부는 증명하지 않는다. 330초 장기 대기는 시험하지 않았다. 프록시 검증은 HTTP 클라이언트로 수행했으며 화면이 API를 호출한다는 증거는 아니다.

## 인계

- 현재 구현 상태: API 모듈·개발 프록시 준비 완료, 기존 합성 화면 유지.
- 남은 작업: PLAN.md 2단계의 JSON 정본/폼 동기화·모델 상세·실행 잠금·결과 표시·메모리 상태 유지.
- 다음 행동: 해당 모듈을 실험 화면에 연결하고 UI 테스트 및 브라우저 실기를 수행한다.
- 실제 서버 제한을 변경하려면 apps/server/.env의 생성 제한만 300으로 수정하고 BE를 재시작한다. 임시 Vite는 검증 후 종료한다.
