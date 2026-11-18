# 실험 화면 3단계 — 검증과 실행 문서 정리

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

[PLAN.md](../../PLAN.md)의 실험 화면 연결 3단계를 현재 작업 트리에서 재검증하고 실행 문서의 불일치를 수정한다. 제품 동작·실제 .env·Windows 설정은 변경하지 않는다.

## 근거와 결정

- 시작 시 작업 트리는 깨끗했으며 HEAD는 a00277e였다. 기존 화면 구현과 [브라우저·Windows 실기 기록](2026-11-08-experiment-screen.md#실제-브라우저windows-검증)을 확인했다.
- 기존 실기는 화면→개발 프록시→실제 BE→Windows 경로의 증거다. 이번에는 같은 제품 코드의 자동 검사를 다시 실행하고 실기를 중복 수행하지 않았다. 기존 측정 시간을 새 측정값으로 해석하지 않는다.
- 서버 README에는 120초 기본값과 웹 연결 미구현 안내가 남아 있었다. 현재 예제의 300초와 실제 실험 화면 연결 상태로 정정했다. 과거 120초 실기 관측은 과거 사실로 보존했다.
- 최초 실행 명령은 locked 의존성·src reload 설정으로 통일하고 기존 .env를 보존하는 복사 명령으로 변경했다. 웹 README에는 수동 인수 순서와 기대 결과를 추가했다.

## 완료 조건과 증거

<!--prettier-ignore-->
| 조건 | 현재 증거 |
| --- | --- |
| 모델 목록·상세·메타데이터와 JSON/폼 동기화 | 화면 테스트의 목록/확장 옵션/think/오래된 상세 응답 시나리오 |
| JSON 문법/root 차단과 정확한 요청 전달 | 화면 invalid-root·envelope 테스트, API 상대 경로·JSON 전송 테스트 |
| 중복 실행 방지·입력 잠금·화면 이동 중 상태 유지 | 화면 pending-request·navigation 테스트 |
| 성공·사고 분리·이전 결과 폐기·실패 입력 보존 | 화면 thinking·new-run·422/404/503/504 테스트, API network·본문 단절·비 JSON 오류 테스트 |
| B1–B4 및 실제 Windows 연결 | 이전 실기 기록의 실제 생성 2회·422·배치·내부 스크롤 관찰; 제품 코드 변경 없음 |
| 실행 문서와 구현 상태 일치 | 루트/서버/웹 README 및 구조 문서를 확인, 서버의 오래된 안내를 수정 |

## 검증 결과

<!--prettier-ignore-->
| 디렉토리 | 명령 | 결과 |
| --- | --- | --- |
| apps/web | `vp install --frozen-lockfile` | 승인된 네트워크 실행에서 cache 재사용, lockfile 변경 없음 |
| apps/web | `vp check` | 최종 formatting·lint·타입 오류/경고 없음 |
| apps/web | `vp test --reporter=dot` | 21개 통과 (API 7·UI 14) |
| apps/web | `vp run build` | TypeScript·production build 성공 |
| apps/server | `UV_CACHE_DIR=/private/tmp/fde-uv-cache uv run --locked pytest -q` | 193개 통과 |
| apps/server | 같은 cache 환경에서 `uv run --locked pyright` | 오류·경고 없음 |
| apps/server | 같은 cache 환경에서 `uv run --locked ruff check .` | 통과 |
| 루트 | 문서 상대 링크의 실제 파일 존재·`git diff --check` | 통과 |

첫 웹 재설치는 샌드박스에서 store hardlink 제한 및 npm DNS 오류를 만났다. 해당 실행을 중단하고 승인된 실행에서 재설치를 마쳤다. 이때 생성된 저장소 내 임시 .pnpm-store만 제거했으며 manifest·lockfile·제품 코드는 변경하지 않았다. 웹 문서 편집 후 formatting 1건은 정리하고 최종 검사를 다시 통과했다.

## 인계

3단계 완료. 개발 프록시는 `vp dev`에만 적용된다. 운영 배포 라우팅과 실제 .env의 300초 적용 여부·장기 330초 대기는 이번 검증 범위가 아니다. 실행 지침은 [웹 README](../../apps/web/README.md), 환경변수 정본은 [서버 예제](../../apps/server/.env.example)를 따른다. 커밋·푸시는 수행하지 않았다.
