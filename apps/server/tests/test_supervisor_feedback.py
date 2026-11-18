"""Supervisor synthesis through HTTP, real gateway parsing and persisted results.

이 모듈은 슈퍼바이저 피드백 합성(합성 LLM 응답 생성 → 파싱 → 검증 → 영속화)
전체를 HTTP 기반 통합 테스트로 검증합니다.

테스트 범위:
- OllamaGateway를 통한 실제 HTTP 요청/응답 흐름 (MockTransport 사용)
- 피드백 생성 중 발생 가능한 다양한 오류(오프라인, 잘못된 참조, 누락된 리뷰,
  중복 기준, 잘림)의 복구 및 재시도
- 피드백 결과의 SQLite 영속화 및 복원
- 다중 답변에 대한 증거 교차 참조 방지
- 위조된 피드백 내용에 대한 Pydantic 검증
- 비정상 종료 후 피드백 상태 복구 및 레코드 삭제
"""

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit, ReflectionSubmit
from server.api.interviews import get_sessions
from server.interview_sessions import InterviewSessions
from server.main import app
from server.ollama_gateway import OllamaGateway, get_ollama_gateway
from server.ollama_types import ExperimentRequest, ExperimentResult
from server.settings import get_settings

# 이 모듈의 모든 테스트는 통합 테스트로 표시합니다.
# 단위 테스트와 분리하여 실행할 수 있도록 합니다.
pytestmark = pytest.mark.integration


def synthesis(payload: dict[str, Any]) -> dict[str, Any]:
    """슈퍼바이저 LLM이 반환할 합성 피드백 페이로드를 생성하는 헬퍼 함수.

    실제 Ollama 서버 대신 호출되어, 테스트에서 제어 가능한 피드백 내용을
    반환합니다. payload에는 대화 메시지(마지막 메시지에 컨텍스트 포함)가
    들어있으며, 이를 파싱하여 답변별 리뷰, 강점, 개선점, 다음 단계 등을
    구성한 딕셔너리를 반환합니다.

    Args:
        payload: Ollama Gateway로 전송될 요청 페이로드. messages[-1].content
            에 JSON 인코딩된 컨텍스트(답변 목록, 답변 출처 등)가 포함됨.

    Returns:
        슈퍼바이저 피드백 딕셔너리. summary, reviews, strengths, improvements,
        next_steps, limitations 키를 가짐.
    """
    # 마지막 메시지의 content를 JSON으로 파싱하여 컨텍스트 추출
    context = json.loads(payload["messages"][-1]["content"])["context"]
    answers = context["answers"]
    refs = list(context["answer_sources"])
    reviews = []
    for answer in answers:
        # 해당 답변의 submission_id와 일치하는 출처만 필터링 (교차 참조 방지)
        own = [
            k
            for k in refs
            if context["answer_sources"][k]["submission_id"] == answer["submission_id"]
        ]
        reviews.append(
            {
                "submission_id": answer["submission_id"],
                # 자기 자신의 출처만 증거로 사용 (최대 1개)
                "evidence_ids": own[:1],
                "opinion": "대안을 비교한 설명이며 조건을 더 명확히 할 수 있습니다.",
                "criteria": [
                    {
                        "criterion": c,
                        "rating": "partial",
                        "rationale": "비교는 언급했으며 측정 조건은 미확인입니다.",
                    }
                    for c in ["specificity", "reasoning", "verification"]
                ],
            }
        )
    # 공통 개선점: 측정 조건 보강 요청
    point = {
        "message": "측정 조건을 덧붙여 다시 설명해 보세요.",
        "evidence_ids": refs[:1],
    }
    return {
        "summary": "선택 근거는 설명했으며 검증 조건을 구체화할 수 있습니다.",
        "reviews": reviews,
        "strengths": [point],
        "improvements": [point],
        "next_steps": [point],
        "limitations": ["실제 업무 수행 능력이나 채용 결과를 판단하지 않습니다."],
    }


async def completed(manager: InterviewSessions) -> str:
    """인터뷰를 생성하고 답변을 제출하여 'completed' 상태로 만드는 헬퍼.

    테스트에서 피드백 흐름을 시작하기 위해 필요한 사전 조건을 구성합니다:
    1. 프로필과 바디 설정으로 인터뷰 생성
    2. 첫 번째 질문이 준비될 때까지 대기
    3. 답변 제출
    4. 인터뷰가 completed 상태가 될 때까지 대기

    Args:
        manager: InterviewSessions 인스턴스

    Returns:
        생성된 인터뷰 식별자(ident)
    """
    ident = manager.create(
        profile(),
        body().model_copy(update={"profile_id": profile().profile_id}),
        Model(),
    ).interview_id
    ready = await settled(manager, ident)
    assert ready.current_question
    manager.submit(
        ident,
        AnswerSubmit(
            submission_id="a",
            question_id=ready.current_question.question_id,
            text="  두 대안을 비용💡으로 비교했습니다.\r\n측정 조건은 미확인입니다.  ",
            input_mode="manual",
        ),
    )
    await settled(manager, ident)
    return ident


async def feedback_settled(client: httpx.AsyncClient, base: str) -> dict[str, Any]:
    """피드백 생성 상태가 'generating'이 아닐 때까지 폴링하는 헬퍼.

    피드백 생성은 비동기 백그라운드 작업으로 수행되므로, 결과가 ready 또는
    error 상태가 될 때까지 주기적으로 조회합니다. 5초 타임아웃을 적용하여
    무한 대기 방지.

    Args:
        client: httpx 비동기 테스트 클라이언트
        base: 인터뷰 API 기본 경로 (예: /api/interviews/{ident})

    Returns:
        최종 피드백 상태가 포함된 인터뷰 결과 JSON 딕셔너리
    """
    async with asyncio.timeout(5):
        while True:
            value = (await client.get(base + "/result")).json()
            if value["final_feedback"]["status"] != "generating":
                return value
            await asyncio.sleep(0.01)


@pytest.mark.parametrize(
    "fault",
    [
        None,  # 정상 케이스: 오류 없음
        "unknown_ref",  # 존재하지 않는 증거 참조 오류
        "missing_review",  # 리뷰 누락 오류
        "duplicate_criterion",  # 중복 기준 오류
        "truncated",  # 응답 잘림 오류 (done_reason=length)
        "offline",  # 게이트웨이 오프라인 (ConnectError)
    ],
)
def test_feedback_contract_recovery_and_storage(
    tmp_path: Path, fault: str | None
) -> None:
    """슈퍼바이저 피드백 계약 검증, 오류 복구, 영속화 통합 테스트.

    이 테스트는 다음 시나리오를 검증합니다:
    1. 피드백 요청 전 상태 확인 (409 Conflict 예상 - 반영 전)
    2. 반영(Reflection) 후 피드백 생성 요청 (202 Accepted, generating 상태)
    3. 게이트웨이 호출이 1회만 발생하는지 확인 (중복 호출 방지)
    4. gate 해제 후 피드백 완료 대기
    5. fault가 주어진 경우: 오류 상태 확인, 재시도 후 ready 상태 확인
    6. 피드백 내용 검증: 요약, 다음 단계, 리뷰, 증거 인용, 기준 등
    7. 중복 피드백 요청 시 동일한 상태 반환 및 게이트웨이 호출 증가 없음
    8. 내보내기(export) 결과와 런타임 내보내기 읽기 검증
    9. 모델 호출 횟수, truncate/shift 플래그 검증
    10. SQLite 영속화 및 새 매니저 인스턴스로 복원 검증

    Args:
        tmp_path: pytest가 제공하는 임시 디렉터리 경로 (SQLite DB 파일용)
        fault: 주입할 오류 유형. None이면 정상 흐름만 테스트.
    """

    async def run() -> None:
        # 임시 SQLite DB 경로. 재시도 지연을 0으로 설정하여 테스트 속도 향상.
        path = tmp_path / "supervisor.sqlite3"
        manager = InterviewSessions(db_path=path, retry_delay=0)
        # 사전 조건: 인터뷰 생성 및 답변 제출 완료
        ident = await completed(manager)
        base = f"/api/interviews/{ident}"
        broken = fault is not None  # 오류 주입 여부
        calls: list[dict[str, Any]] = []  # 게이트웨이 호출 기록 (중복 호출 검증용)
        gate = asyncio.Event()  # 게이트웨이 응답 제어용 이벤트 (동기화)

        async def provider(request: httpx.Request) -> httpx.Response:
            """MockTransport를 통해 호출될 가짜 Ollama 서버 핸들러.

            실제 네트워크 요청 없이 OllamaGateway의 HTTP 흐름을 시뮬레이션합니다.
            fault에 따라 다양한 오류 시나리오를 주입할 수 있습니다.

            Args:
                request: httpx 요청 객체

            Returns:
                httpx 응답 객체. 정상 시 200과 합성 피드백 JSON, 오프라인 시 ConnectError.
            """
            payload = json.loads(request.content)
            calls.append(payload)  # 호출 기록 저장 (중복 호출 검증용)
            await gate.wait()  # 테스트가 gate.set()을 호출할 때까지 대기 (동기화)
            if broken and fault == "offline":
                # 게이트웨이 오프라인 시뮬레이션: 연결 오류 발생
                # 에러 메시지에 "private"이 포함되지 않아야 함 (민감 정보 누출 방지)
                raise httpx.ConnectError("private host detail", request=request)
            value = synthesis(payload)
            # 오류 유형에 따라 피드백 내용 조작 (계약 위반 시뮬레이션)
            if broken and fault == "unknown_ref":
                # 존재하지 않는 증거 ID 참조 (계약 위반)
                value["strengths"][0]["evidence_ids"] = ["invented"]
            if broken and fault == "missing_review":
                # 리뷰 목록 비움 (계약 위반)
                value["reviews"] = []
            if broken and fault == "duplicate_criterion":
                # 중복 기준 항목 (계약 위반)
                value["reviews"][0]["criteria"][1] = value["reviews"][0]["criteria"][0]
            return httpx.Response(
                200,
                json={
                    "model": "synthetic",
                    "done": True,
                    # truncated 오류 시 done_reason=length, 그 외는 stop
                    "done_reason": "length"
                    if broken and fault == "truncated"
                    else "stop",
                    "message": {"role": "assistant", "content": json.dumps(value)},
                },
            )

        # OllamaGateway 인스턴스 생성. resolver로 합성 서버 URL 반환,
        # transport로 MockTransport(provider) 사용 (실제 HTTP 호출 없음).
        gateway = OllamaGateway(
            get_settings(),
            resolver=lambda: "http://synthetic",
            transport=httpx.MockTransport(provider),
        )
        # 전역 앱 상태 격리: 다른 테스트와의 간섭 방지 (app.state.interviews 및 dependency_overrides)
        old_overrides = app.dependency_overrides.copy()
        old_interviews = getattr(app.state, "interviews", None)
        if hasattr(app.state, "interviews"):
            del app.state.interviews
        app.dependency_overrides.update(
            {get_sessions: lambda: manager, get_ollama_gateway: lambda: gateway}
        )
        try:
            # ASGI 전송을 사용하는 httpx 비동기 클라이언트로 FastAPI 앱 테스트
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                # 1. 반영 전 피드백 요청: 409 Conflict 예상 (이미 진행 중이거나 precondition 실패)
                assert (await client.post(base + "/feedback")).status_code == 409

                # 2. 반영(Reflection) 제출: 피드백 생성을 위한 사전 조건 충족
                manager.reflect(ident, ReflectionSubmit(items=[]))

                # 3. 피드백 생성 요청: 202 Accepted, generating 상태 반환
                first = await client.post(base + "/feedback")
                assert first.status_code == 202
                assert first.json()["final_feedback"]["status"] == "generating"

                # 4. 중복 피드백 요청도 202 반환 (이미 생성 중이므로 재시도 아님)
                assert (await client.post(base + "/feedback")).status_code == 202

                # 5. 게이트웨이 호출이 정확히 1회만 발생했는지 확인 (중복 호출 방지)
                # 합성 게이트웨이 호출은 비동기 태스크로 스케줄되므로, 호출이 등록될 때까지 짧은 폴링을 한다.
                for _ in range(100):
                    if calls:
                        break
                    await asyncio.sleep(0.01)
                assert len(calls) == 1

                # 6. 인터뷰 상태가 completed인지 확인
                assert (await client.get(base)).json()["status"] == "completed"

                # 7. gate 해제: 대기 중인 게이트웨이 응답 처리 시작
                gate.set()

                # 8. 피드백이 완료될 때까지 대기 (ready 또는 error)
                value = await feedback_settled(client, base)

                # 9. 제출된 답변 텍스트 검증 (원본 보존 확인)
                assert value["submitted_answers"][0]["text"].startswith("  두 대안")

                # 10. 오류 주입 케이스: 오류 상태 및 복구 검증
                if fault:
                    state = value["final_feedback"]
                    # 오류 상태이며 내용은 None
                    assert state["status"] == "error" and state["content"] is None
                    # 재시도 가능 오류여야 함
                    assert state["error"]["retryable"]
                    # 에러 메시지에 민감 정보("private")가 누출되지 않아야 함
                    assert "private" not in state["error"]["message"]
                    # 인터뷰 자체는 completed 상태 유지
                    assert (await client.get(base)).json()["status"] == "completed"
                    # 오류 플래그 해제 후 재시도
                    broken = False
                    assert (await client.post(base + "/feedback")).status_code == 202
                    value = await feedback_settled(client, base)

                # 11. 최종 피드백 상태 검증: ready, 에러 없음
                state = value["final_feedback"]
                assert state["status"] == "ready" and state["error"] is None
                content = state["content"]
                # 요약과 다음 단계가 비어있지 않아야 함
                assert content["summary"] and content["next_steps"]
                review = content["reviews"][0]
                # 리뷰의 submission_id가 제출한 답변과 일치
                assert review["submission_id"] == "a"
                # 리뷰의 question_id가 현재 질문과 일치
                assert review["question_id"] == value["questions"][0]["question_id"]
                # 증거 인용이 제출된 답변 텍스트에 포함되어야 함 (교차 참조 방지)
                assert (
                    review["evidence"][0]["quote"]
                    in value["submitted_answers"][0]["text"]
                )
                # 세 가지 평가 기준이 모두 포함되어야 함
                assert {c["criterion"] for c in review["criteria"]} == {
                    "specificity",
                    "reasoning",
                    "verification",
                }
                # 점수는 None, 결과는 deferred (평가 보류)
                assert value["score"] is None and value["outcome"] == "deferred"

                # 12. 중복 피드백 요청 시 동일한 상태 반환 및 게이트웨이 호출 증가 없음
                count = len(calls)
                assert (await client.post(base + "/feedback")).json()[
                    "final_feedback"
                ] == state
                assert len(calls) == count

                # 13. 내보내기(export) 결과 검증: 마지막 피드백 호출의 요약이 내용과 일치
                export = (await client.get(base + "/export")).json()
                assert (
                    export["feedback_calls"][-1]["response"]["value"]["summary"]
                    == content["summary"]
                )

                # 14. 런타임 내보내기 읽기 검증: 인터뷰 ID 일치
                from server.evaluation.runtime_review import read_runtime_export

                assert read_runtime_export(json.dumps(export)).interview_id == ident

                # 15. 모델 호출 횟수 검증 (오프라인 재시도로 2회 예상)
                assert len(export["model_calls"]) == 2
                # 마지막 호출에서 truncate/shift 플래그가 False여야 함 (정상 처리)
                assert calls[-1]["truncate"] is False and calls[-1]["shift"] is False

                # 16. 매니저 종료 후 새 인스턴스로 DB 복원 검증 (영속화 확인)
                await manager.close()
                restored = InterviewSessions(db_path=path)
                assert (
                    restored.result(ident).model_dump(mode="json")["final_feedback"]
                    == state
                )
                await restored.close()
        finally:
            # 의존성 오버라이드 및 앱 상태 복원: 다른 테스트에 영향 없도록 정리
            app.dependency_overrides.clear()
            app.dependency_overrides.update(old_overrides)
            if hasattr(app.state, "interviews"):
                del app.state.interviews
            if old_interviews is not None:
                app.state.interviews = old_interviews
            await manager.close()

    asyncio.run(run())


class TwoQuestionModel(Model):
    """두 번째 질문을 생성하는 테스트용 모델.

    기본 Model.chat()을 호출한 후, 오프닝이 아닌 작업이고 일반 질문 수가 2개 미만이면
    다음 질문(next_question)을 추가로 설정합니다. 다중 답변 시나리오를 테스트하기 위해
    사용됩니다.
    """

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        response = await super().chat(body)
        payload = json.loads(body.request.messages[-1].content)
        if (
            payload["task"]["operation"] != "opening"
            and payload["context"]["limits"]["regular_count"] < 2
        ):
            assert isinstance(response.value, dict)
            value: dict[str, Any] = dict(response.value)
            value["next_question"] = {
                "text": "검증 방법을 설명해 주세요.",
                "intent": "조건 확인",
                "bases": [{"kind": "jd", "ref": "E01"}],
            }
            response = response.model_copy(
                update={"value": value, "content": json.dumps(value)}
            )
        return response


class SupervisorModel:
    """슈퍼바이저 피드백 생성을 위한 테스트용 모델.

    실제 Ollama 호출 없이 synthesis()를 직접 호출하여 피드백 결과를 반환합니다.
    test_archived_feedback_restart_recovery_and_deletion 등에서 사용됩니다.
    """

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        from server.ollama_types import ExperimentResult

        value = synthesis(body.request.model_dump(mode="json"))
        return ExperimentResult(
            request_id=body.request_id,
            value=value,
            content=json.dumps(value),
            raw_response={"message": {"content": json.dumps(value)}},
        )


def test_synthesis_covers_multiple_answers_and_rejects_cross_answer_evidence() -> None:
    """다중 답변에 대한 슈퍼바이저 합성 검증 및 교차 참조/위조 방지 테스트.

    이 테스트는 다음을 검증합니다:
    1. 두 개의 답변에 대해 각각 별도의 리뷰가 생성되는지
    2. 각 리뷰의 증거 인용이 해당 답변의 텍스트와 일치하는지
    3. 교차 참조(cross_answer): 한 리뷰의 evidence_ids를 다른 리뷰의 것으로 교체 시 ValueError
    4. 중복 답변(duplicate_answer): 한 리뷰를 다른 리뷰로 복제 시 ValueError
    5. 유출된 출처(leaked_source): summary에 evidence_ids를 넣는 등 계약 위반 시 ValueError
    6. 위조된 피드백: 원문에 없는 인용을 포함한 경우 Pydantic ValidationError
    """
    from pydantic import ValidationError

    from server.api.contracts import InterviewResult
    from server.supervisor_feedback import request, resolve

    async def run() -> None:
        # 인메모리 매니저 (DB 파일 없음)
        manager = InterviewSessions()
        # 일반 질문 2개, 후속 질문 0개로 설정
        config = body(max_regular=2, max_followups=0).model_copy(
            update={"profile_id": profile().profile_id}
        )
        # TwoQuestionModel 사용: 두 번째 질문 생성
        ident = manager.create(profile(), config, TwoQuestionModel()).interview_id
        # 두 개의 답변 제출
        for i in range(2):
            ready = await settled(manager, ident)
            assert ready.current_question
            manager.submit(
                ident,
                AnswerSubmit(
                    submission_id=f"a{i}",
                    question_id=ready.current_question.question_id,
                    text=[
                        "대안별 비용을 비교했습니다.",
                        "아직 운영 환경에서 측정하지 않았습니다.",
                    ][i],
                    input_mode="manual",
                ),
            )
        await settled(manager, ident)
        # 반영 제출: 피드백 생성 요청 객체 생성
        result = manager.reflect(ident, ReflectionSubmit(items=[]))
        req = request(result, profile(), config.config, "multi")
        value = synthesis(req.request.model_dump(mode="json"))
        content = resolve(value, result)
        # 두 개의 리뷰가 생성되어야 함
        assert len(content.reviews) == 2
        # 두 번째 리뷰의 증거 인용이 두 번째 답변 텍스트와 일치
        assert content.reviews[1].evidence[0].quote == result.submitted_answers[1].text
        # 계약 위반 시나리오 각각 ValueError 발생 검증
        for fault in ["cross_answer", "duplicate_answer", "leaked_source"]:
            candidate = json.loads(json.dumps(value))
            if fault == "cross_answer":
                # 교차 참조: 첫 번째 리뷰의 evidence_ids를 두 번째 것으로 교체
                candidate["reviews"][0]["evidence_ids"] = candidate["reviews"][1][
                    "evidence_ids"
                ]
            elif fault == "duplicate_answer":
                # 중복 답변: 두 번째 리뷰를 첫 번째 리뷰로 복제
                candidate["reviews"][1] = candidate["reviews"][0]
            else:
                # 유출된 출처: summary에 evidence_ids를 넣어 계약 위반
                candidate["summary"] = candidate["reviews"][0]["evidence_ids"][0]
            with pytest.raises(ValueError):
                resolve(candidate, result)
        # 위조된 피드백: 원문에 없는 인용을 포함한 경우 Pydantic 검증 실패
        forged = result.model_dump(mode="json")
        forged["final_feedback"] = {
            "status": "ready",
            "content": content.model_dump(mode="json"),
        }
        forged["final_feedback"]["content"]["reviews"][0]["evidence"][0]["quote"] = (
            "원문에 없는 인용"
        )
        with pytest.raises(ValidationError):
            InterviewResult.model_validate_json(json.dumps(forged))
        await manager.close()

    asyncio.run(run())


def test_archived_feedback_restart_recovery_and_deletion(tmp_path: Path) -> None:
    """비정상 종료 후 피드백 상태 복구 및 레코드 삭제 테스트.

    이 테스트는 다음을 검증합니다:
    1. 피드백 생성 중 매니저가 종료(비정상 종료 시뮬레이션)
    2. DB에 'generating' 상태와 'pending' 피드백 호출이 남음
    3. 새 매니저 인스턴스로 DB를 다시 열었을 때: 오류 상태로 복구, 피드백 호출은 cancelled
    4. 새 피드백 생성 요청 후 ready 상태로 전환
    5. 레코드 삭제 후 목록이 비어있는지 확인
    """
    from server.api.contracts import FinalFeedbackState
    from server.interview_storage import InterviewStore

    async def run() -> None:
        path = tmp_path / "archive.sqlite3"
        manager = InterviewSessions(db_path=path)
        # 인터뷰 생성 및 답변 제출 완료
        ident = await completed(manager)
        # 반영 제출 (피드백 생성 트리거)
        manager.reflect(ident, ReflectionSubmit(items=[]))
        # 매니저 종료: 비정상 종료 시뮬레이션 (피드백 생성 미완료 상태 남음)
        await manager.close()
        # DB에 직접 기록 수정: 비정상 종료 후 남은 'generating' 상태 시뮬레이션
        store = InterviewStore(path)
        record = store.load()[ident]
        record.result.final_feedback = FinalFeedbackState(
            status="generating", request_id="old"
        )
        record.feedback_calls = [{"outcome": "pending"}]
        store.save(record)
        # 새 매니저 인스턴스로 DB 재오픈: 복구 로직 검증
        archived = InterviewSessions(db_path=path)
        # 인터뷰는 completed 상태 유지
        assert archived.get(ident).status == "completed"
        # 피드백은 오류 상태로 복구 (generating → error)
        assert archived.result(ident).final_feedback.status == "error"
        # 피드백 호출은 cancelled로 표시
        assert archived.export(ident)["feedback_calls"][0]["outcome"] == "cancelled"
        # 새 피드백 생성 요청
        archived.generate_feedback(ident, SupervisorModel())
        # 피드백이 ready 상태가 될 때까지 대기
        async with asyncio.timeout(5):
            while archived.result(ident).final_feedback.status == "generating":
                await asyncio.sleep(0)
        assert archived.result(ident).final_feedback.status == "ready"
        await archived.close()
        # 다시 오픈해도 ready 상태 유지 (영속화 확인)
        reopened = InterviewSessions(db_path=path)
        assert reopened.result(ident).final_feedback.status == "ready"
        # 레코드 삭제 후 목록 비어있는지 확인
        reopened.delete(ident)
        assert reopened.list() == []
        await reopened.close()

    asyncio.run(run())


def test_shutdown_cancels_only_feedback_and_late_result_cannot_recreate_deleted_record(
    tmp_path: Path,
) -> None:
    class SlowSupervisor(SupervisorModel):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            await asyncio.Event().wait()
            return await super().chat(body)

    async def run() -> None:
        path = tmp_path / "cancel.sqlite3"
        manager = InterviewSessions(db_path=path)
        ident = await completed(manager)
        manager.reflect(ident, ReflectionSubmit(items=[]))
        manager.generate_feedback(ident, SlowSupervisor())
        await asyncio.sleep(0)
        await manager.close()
        assert manager.get(ident).status == "completed"
        assert manager.result(ident).final_feedback.status == "error"
        manager.generate_feedback(ident, SlowSupervisor())
        await asyncio.sleep(0)
        manager.delete(ident)
        await asyncio.sleep(0)
        assert manager.list() == []
        await manager.close()
        assert InterviewSessions(db_path=path).list() == []

    asyncio.run(run())
