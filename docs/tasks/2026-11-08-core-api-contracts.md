# 핵심 화면 API 계약 작성

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-08

## 목표와 범위

준비·면접·결과·실험 PoC를 위한 HTTP 계약을 정의한다. 계약 타입, 라우터 등록, 문서화를 완료했다. 신규 API의 성공 응답은 계약 선언이며 실행 기능은 구현하지 않았다. 기존 `GET /api/health`만 정상 상태 응답을 제공한다.

## 근거와 결정

- [화면별 기능과 배치 기록](2026-11-08-web-layout-poc.md), [구조와 책임](../architecture.md), [용어집](../../GLOSSARY.md)을 기준으로 한다.
- 요청·응답의 정본은 [Pydantic 계약](../../apps/server/src/server/api/contracts.py)과 [기존 Ollama 타입](../../apps/server/src/server/ollama_types.py)이다. HTTP 경로·상태 코드는 등록된 라우터가 소유한다.
- 서버 실행 후 `/openapi.json`에서 기계 판독 계약, `/docs`에서 대화형 문서를 확인한다. 별도 JSON Schema 사본·TypeScript SDK·스키마 생성기는 추가하지 않았다.
- [JobProfile](../../packages/fde-profile/README.md)은 로컬 editable 의존성으로 재사용한다. 프로필 자료 파일을 실제로 읽는 기능과는 별개다.

## 화면별 API 매핑

아래 성공 응답은 모두 OpenAPI의 `200` 계약이다. 현재 유효 요청의 실제 응답은 `501`이다.

<!--prettier-ignore-->
| 화면·기능 | 메서드·경로 | 요청 | 성공 응답 타입 |
| --- | --- | --- | --- |
| 준비: JD 목록 | GET `/api/profiles` | 없음 | `list[ProfileSummary]` |
| 준비: JD 상세 | GET `/api/profiles/{profile_id}` | 프로필 ID | `ProfileDetail` = `JobProfile` |
| 준비: 면접 시작 | POST `/api/interviews` | `InterviewCreate` | `InterviewSnapshot` |
| 면접: 현재 상태·질문·시계·확정 답변 | GET `/api/interviews/{interview_id}` | 면접 ID | `InterviewSnapshot` |
| 면접: 답변 전송 | POST `/api/interviews/{interview_id}/answers` | `AnswerSubmit` | `InterviewSnapshot` |
| 면접: 사용자 중단 | POST `/api/interviews/{interview_id}/interrupt` | 면접 ID, 본문 없음 | `InterviewSnapshot` |
| 결과: 평가·피드백 | GET `/api/interviews/{interview_id}/result` | 면접 ID | `InterviewResult` |
| 실험: 설치 모델 목록 | GET `/api/models` | 없음 | `ModelList` = SDK `ListResponse` |
| 실험: 모델 메타데이터 | POST `/api/models/show` | `ModelShowRequest` = `ModelRequest` | `ModelDetail` = SDK `ShowResponse` |
| 실험: 요청 실행 | POST `/api/experiments/chat` | `ExperimentRequest` | `ExperimentResult` |

## 계약의 의미와 실패 응답

- 면접 시작 요청은 프로필 ID·지원 자료 텍스트·`ModelConfig`를 받는다. 복수 JD의 선택 순서는 웹이 관리하고 각 면접은 독립된 ID를 사용한다.
- 면접 스냅샷은 현재 질문·정규 질문 수·확정 답변·서버 시각·질문 묶음과 전체 면접의 마감 시각을 표현한다. 진행 중 점수·평가는 포함하지 않는다. 실제 시계 계산과 상태 전환은 미구현이다.
- 답변은 전송 ID·질문 ID·텍스트·`manual` 또는 `external_transcription` 입력 모드로 구분한다. 공백뿐인 답변은 거부하고 유효한 텍스트의 공백·줄바꿈은 보존한다. 초안은 제출하지 않는다.
- 결과는 `pass`, `fail`, `deferred`, `interrupted`로 구분한다. 역량의 `null`은 미평가이며 0점과 다르다. 중단 결과는 총점·피드백이 `null`이고 평가 목록은 비어야 한다.
- 실험 요청은 `request_id`, 기존 `ChatRequest`, `expose_thinking`을 받는다. `stream=false`만 허용한다. 시스템 메시지·과거 메시지·설정을 요청에 명시하며 과거 메시지를 제외해 실험 컨텍스트를 초기화한다. 면접 기록 초기화를 의미하지 않는다.
- 사고·최종 내용·구조화 값·원문·통계는 서로 다른 필드다. 사고 표시 비활성 시 원문에서도 사고를 제거하는 실행 처리는 후속 과제다. 현재 계약 타입 자체가 원문을 정제하지 않으며 신규 API는 원문을 반환하지 않는다.
- 유효 요청은 `ApiError` 형식으로 `501`을 반환한다. 답변 제출에서는 전송 ID, 실험에서는 요청 ID를 오류의 `request_id`에 반영하며 다른 경로에서는 `null`이다.
- 잘못된 요청은 FastAPI 기본 `422` 검증 응답을 사용한다. `ApiError`로 재포장하지 않는다.

합성 답변 요청 예시:

```json
{ "submission_id": "s1", "question_id": "q1", "text": "합성 답변입니다.", "input_mode": "manual" }
```

현재 응답 예시(HTTP 501):

```json
{
  "code": "not_implemented",
  "message": "This operation is not implemented yet.",
  "request_id": "s1",
  "retryable": false
}
```

## 완료 조건

- [x] 기존 타입을 재사용하는 요청·응답 계약 작성
- [x] 네 라우터와 신규 10개 경로 등록
- [x] 성공·501 응답의 OpenAPI 선언과 기본 422 검증 확인
- [x] 화면별 매핑·정본·미구현 범위 문서화

## 작업 순서

1. Pydantic 계약과 로컬 프로필 의존성을 추가한다.
2. 미구현 응답만 반환하는 라우터를 앱에 등록한다.
3. 실제 코드·OpenAPI와 이 기록을 대조하고 서버 README에 진입 링크를 추가한다.

## 검증 결과

저장소 루트에서 실행. 문서화 단계에서 재검증한 결과다.

<!--prettier-ignore-->
| 명령 또는 확인 | 결과·증거 |
| --- | --- |
| `uv run --project apps/server --locked --no-sync pytest apps/server/tests -q` | 90개 통과. 계약·라우터·OpenAPI·기존 서버 동작 포함 |
| `uv run --project apps/server --locked --no-sync pyright apps/server/src apps/server/tests` | 기존 테스트의 모듈 속성·재노출 심볼 관련 오류 5건. 이번 문서 변경으로 수정하지 않음 |
| 문서 상대 링크와 경로·응답 모델 대조 | 연결 대상 존재, 신규 10개 경로의 200·501 선언 확인 |
| `git diff --check` | 통과 |

실제 Windows·Ollama 추론, 면접 진행·평가, 브라우저 연결을 검증한 결과가 아니다.

## 인계

- 현재 구현 상태: 타입·라우터·OpenAPI까지 작성. 신규 API는 501이며 웹은 미연결이다.
- 남은 작업: 카탈로그 조회, 면접 상태·시계·판정·중복 제출 처리, Ollama 호출·구조화 검증·사고 원문 정제, 웹 연결.
- 후속 범위: 스트리밍, 새 JD 자동 생성, 영속 저장·내보내기·삭제. 종료 임계값은 이 계약 작성으로 확정하지 않았다.
- 다음 행동: 후속 실행 기능을 정할 때 현재 계약과 실패·상태 유지 규칙을 함께 검토한다. 성공 응답 모델 선언을 실행 완료로 해석하지 않는다.
