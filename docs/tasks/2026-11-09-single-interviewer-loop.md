# 대화 중심 PoC 2단계 — 단일 면접관 판단 루프

- 상태: implementation drafted / verification blocked (기능 브랜치에 격리, FDE 앱 환경 검증 미완료)
- 담당: ChatGPT
- 갱신일: 2026-11-09

## 목표와 범위

[11월 9일 가설·수용 기준](../conversation-poc-acceptance-2026-11-09.md)에 맞춰, 실제 JD 기반 `JobProfile` 1개·지원자 이력서 텍스트 1개·모델 설정을 입력으로 받은 **단일 면접관 판단 루프**를 서버 내부 객체로 구현한다. 모델이 처음 질문을 만들고 각 확정 답변 후 관찰→확인/심화/전환을 제안하되, 서버가 턴·상한·근거를 확인한다.

면접 HTTP API의 501 제거, 웹 연결, 저장/시계/점수/사용자 회고 수집은 3~5단계로 보류한다. 현재 `docs/product-plan.md`의 전체 MVP 요구를 한꺼번에 구현하지 않는다.

## 설계와 구현

- 신규 `apps/server/src/server/interview_loop.py`: `InterviewLoop(profile, materials_text, config, model, max_regular=3, max_followups=2)`. `start()` → 첫 정규 질문, `submit_answer(question_id, submission_id, text)` → 다음 정규·후속 질문 또는 완료, `interrupt()` → 중단.
- **모델 경계:** `InterviewModel.chat(ExperimentRequest) -> ExperimentResult` 프로토콜. 현재 `OllamaGateway.chat`가 이 서명을 구현하므로 별도 LLM 프레임워크/모델 설정을 추가하지 않는다. HTTP 라우터에서 주입·수명 관리는 3단계 과제다.
- **생성 계약:** 시작은 `QuestionDraft`(질문·의도·출처). 답변 이후 `DecisionDraft`(행동·답변의 정확한 인용·관찰·미확인 사항·선택 이유·근거·다음 질문)로 제한한다. Pydantic JSON Schema를 모델에 제공하고 다시 구조화 결과를 검사한다.
- **출처 분리:** JD 출처 근거 `evidence.id`, 프로필 연습 기준 `competency.id`, 이력서 실제 인용 부분 문자열을 각각 `jd/practice/resume`로 구분한다. 첫 질문은 JD와 이력서 근거 양쪽이 필수. 추후 질문은 실제 존재하는 출처/인용만 사용한다.
- **답변 관찰:** 모델 판단이 사용자의 _직전_ 확정 답변의 공백 아닌 실제 문자열을 인용하는지 확인한다. 누락을 낮은 역량으로 판단하지 않도록 프롬프트에서 명시하며 점수·채용 결과 필드는 두지 않는다. **문장의 의미까지 기계적으로 진위 판정하는 것은 아직 하지 않는다.**
- **결정적 상한:** 정규 1~3개, 각 묶음 후속 0~2개. followup 한도에서는 `transition`만 허용한다. 각 제안이 한도를 넘기거나 출처·인용이 잘못되면 전체 답변 커밋을 거부하고 같은 질문을 유지한다.
- **상태:** 메모리의 질문·답변·판단 로그, 현재 질문·정규/후속 수·종료/중단 여부. 요청을 `asyncio.Lock`으로 직렬화하며 실제 파일이나 DB에는 쓰지 않는다. 프로필·모델 설정은 deep copy한다.

## 합성 테스트 작성

신규 `apps/server/tests/test_interview_loop.py`에서 외부 Ollama를 호출하지 않는 `FakeModel`과 합성 `JobProfile`을 사용한다.

- 처음 질문의 JD·이력서 전달 및 두 출처 인용
- 확인→긍정적 심화→전환→종료, 근거·문자열 인용·질문 묶음 추적
- 정규 질문 1개/후속 0개 종료, 정규/후속 최대 한도 초과 거절
- 존재하지 않는 JD ID·이력서 인용·답변 인용·무효 선택·질문 누락 거절 및 상태 무변경
- 중복 전송·오래된 질문·중단/종료 이후 처리·외부 모델 실패의 상태 무변경

## 검증 결과와 차단 사항

<!--prettier-ignore-->
| 항목 | 결과 |
| --- | --- |
| 프로젝트 시작 상태 | `main` / `ebec4fd2...`, 기존 1단계 문서 변경 2건 보존 |
| `start_project_task(unit, targets=[tests/test_interview_loop.py])` | 실패(exit 4): 고정 작업의 기준 디렉터리가 저장소 루트라 파일을 찾지 못함 |
| `start_project_task(unit, targets=[apps/server/tests/test_interview_loop.py])` | 실패(exit 4): 루트에서 실행되는 `uv run --locked pytest`가 `server` 패키지를 찾지 못해 conftest import 실패. 테스트 0건 수집 |
| 재개 시 임시 설정 실험 | 루트 `pytest.ini` 및 `conftest.py`를 각각 임시 생성해 재시도했으나 모두 `server` import 시점에서 중단. 두 임시 파일 모두 삭제하고 복구 확인 |
| 루트 Pyright 검사 | `uv run --locked pyright`는 실행됐으나 패키지별 환경 부재로 전체 138 오류(기존 파일 포함), 새 코드에 대한 유효한 타입 검증으로 간주 불가 |
| 문서/코드 변경 | 면접 API/프런트엔드/기존 패키지 파일 수정하지 않음. 새 모델과 테스트 코드는 작성됐으나 통과를 주장하지 않음 |
| 미수행 | FDE `apps/server` 디렉터리에서의 `uv run --locked pytest tests/test_interview_loop.py`, `pyright`, `ruff check .`, `ruff format --check .` / `git diff --check` |

차단 원인은 현재 플러그인의 **시작 시 등록된 `config.toml` 작업**이 이전 프로젝트의 루트 `src/tests` 디렉터리를 기준으로 구성돼 있고 FDE 앱 경로·Python project를 지정하지 않는 것이다. 실행 도구가 `cwd`나 임의 명령을 받지 않고, 작업 설정 변경도 MCP 재시작 전에는 반영되지 않는다. 이를 코드 오류 또는 테스트 성공으로 해석하지 않는다.

## 후속 조치

1. 현재 `local-dev-mcp` 구현·등록 명령은 변경하지 않는다. FDE 앱 실행이 가능한 별도 환경에서 `cd apps/server && uv sync --locked && uv run --locked pytest -m unit && uv run --locked pytest -m integration && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked pyright` 수행. 실패 시 해당 오류를 수정한다.
2. 2단계 **테스트 통과 후** 3단계로 진입: `POST /api/interviews`·답변 전송·상태 조회와 웹 지원 자료 전달 연결.
3. 사용자에게 유용한 새로운 인식이 발생했는지는 4단계의 **사전/사후 사용자 회고**로 검증하며 모델만의 주장으로 완료 처리하지 않는다.

실제 지원 자료·전사 기록·채용 회사 관련 미확인 주장·비밀값을 테스트에 추가하지 않았다. 기능 브랜치에는 검증 보류 상태를 명확히 표시한다. 커밋 여부·SHA는 실제 Git 작업 결과를 기준으로 별도 확인한다.
