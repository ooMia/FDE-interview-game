# 실험 화면 입력·실행 연결

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

[PLAN.md](../../PLAN.md) 웹 연결 2단계. JSON 정본·폼 동기화, 모델 목록/상세, 요청 실행·최신 결과, 화면 이동 중 상태 유지. 준비·면접·결과 PoC는 유지한다.

## 근거와 결정

- 기존 API 모듈과 Python 계약을 사용한다. JSON 문법과 객체 root만 클라이언트에서 검사하며 상세 계약은 서버 422로 처리한다.
- 실험 컴포넌트를 계속 마운트하고 비활성 시 display:none 처리한다. 첫 진입 전에는 모델 목록을 조회하지 않는다.
- 목록/상세 비동기 응답은 cleanup stale flag로 폐기한다. 자동 모델 선택이나 자동 재시도는 없다.
- 실행 시 요청 UUID·snapshot을 고정하고 ref로 같은 틱 중복 실행도 차단한다. 실행 중 편집·표시 옵션을 잠근다.

## 완료 조건

- [x] JSON과 폼 동기화, 모델·상세 및 미확인 지원 표시
- [x] 단일 요청 실행·경과 시간·화면 이동 중 상태 유지
- [x] 송신·구조화 값·최종 내용·사고·raw·통계·실패 표시
- [x] UI 자동 테스트 및 검사·빌드 통과, 실기 범위 별도 기록

## 검증 결과

<!--prettier-ignore-->
| 범위 | 검증 | 결과 |
| --- | --- | --- |
| apps/web | `vp check` | formatting·lint·타입 경고/오류 없음 |
| apps/web | `vp test` | 21개 통과: 기존 API 7개·UI 14개 |
| apps/web | `vp run build` | TypeScript·production build 통과 |
| apps/server | `UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked pytest -q` | 193개 통과 |
| apps/server | 같은 cache 환경에서 `uv run --locked pyright`, `uv run --locked ruff check .` | 오류·경고 없음, Ruff 통과 |
| 루트 | `git diff --check` | 통과 |
| 독립 코드 검토 | stage2_review 읽기 전용 검토 | 차단 결함 없음 |

UI 테스트는 fetch 경계만 대체한다. JSON/폼 양방향 동기화와 확장 필드 보존, think 생략/false/문자열, 첫 진입 전 조회 없음, 목록 빈 값/실패/명시적 재조회, stale 상세 응답 폐기, JSON 문법/배열/null 차단, 단일 실행·잠금·탭 이동 유지, 새 실행/사고 표시 전환 시 결과 폐기, 사고/최종 내용 분리, HTTP 422/404/503/504 후 입력 보존을 검증했다. 네트워크·비 JSON 실패는 기존 API 테스트가 검증한다.

### 실제 브라우저·Windows 검증

임시 `vp dev --host 127.0.0.1 --port 5178 --strictPort`와 ego-browser를 사용했다. 화면 버튼→API 모듈→Vite 프록시→실행 중 BE→Windows Ollama 실제 경로이며 mock은 없다.

- 첫 실험 진입 시 모델 5개 조회. gemma4:e4b-it-q4_K_M 직접 선택, 상세의 thinking.values=false/true 표시.
- think=false·expose_thinking=false: 화면 경과 시간 약 14.9초에 value={"reply":"hello"}. UUID 송신 스냅샷·stream=false·입력 잠금 해제를 확인했다. 실행 중 준비 탭으로 이동 후 돌아와 생성 중 상태가 유지됐다.
- think=true·expose_thinking=true: 약 1.4초에 같은 구조화 값, 사고 127자와 최종 내용을 별도 영역에 표시했다. 원문 사고는 저장소에 기록하지 않는다.
- 사고 표시 해제 시 기존 value/raw/사고 결과가 사라졌다.
- JSON을 {}로 입력하고 실행: 실제 서버 422 detail 표시, 편집기 {} 유지. 이후 수동으로 요청을 복원했다.
- B1–B4 전환 후 세 패널·1280×680 외곽 고정 배치 유지. 결과 패널 내부 scrollHeight=1177, clientHeight=492로 긴 출력이 내부 스크롤된다. 전체 화면 캡처를 직접 확인했다. 좁은 viewport의 가로 스크롤은 기존 고정 화면 제약이다.
- 검증 캡처는 `/private/tmp/fde-step2-*.png`, 브라우저 TaskSpace는 검증 후 종료했다. 실제 `.env`·Windows 설정·모델 설치는 변경하지 않았다.

초기 설치는 샌드박스 네트워크 제한으로 진행되지 않아 중단하고 승인된 네트워크 실행으로 개발 의존성을 설치했다. 초기 테스트는 jsdom 부재로 수집 실패였으며 이후 실제 assertion 실패(유효하지 않은 JSON에 중복 alert 표시)를 확인하고 고쳤다. 동기 effect 상태 갱신에 대한 React 경고는 이벤트 기반 첫 마운트와 모델별 응답 상태 파생으로 제거했다. 최종 검증은 경고 없이 통과했다.

## 인계

2단계 완료. 준비·면접·결과 PoC와 기존 B1–B4를 유지했다. `@testing-library/react`·`jsdom`은 개발 의존성만 추가했다.

계획 3단계의 UI 테스트·브라우저 실기·실행/구조 문서 갱신도 이번 구현 검증과 함께 충족해 완료로 표시했다. 추가 요구가 있으면 그 범위만 검증한다. 커밋·푸시는 수행하지 않았다.
