"""Supervisor synthesis through HTTP, real gateway parsing and persisted results."""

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

pytestmark = pytest.mark.integration


def synthesis(payload: dict[str, Any]) -> dict[str, Any]:
    context = json.loads(payload["messages"][-1]["content"])["context"]
    answers = context["answers"]
    refs = list(context["answer_sources"])
    reviews = []
    for answer in answers:
        own = [
            k
            for k in refs
            if context["answer_sources"][k]["submission_id"] == answer["submission_id"]
        ]
        reviews.append(
            {
                "submission_id": answer["submission_id"],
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
    async with asyncio.timeout(5):
        while True:
            value = (await client.get(base + "/result")).json()
            if value["final_feedback"]["status"] != "generating":
                return value
            await asyncio.sleep(0.01)


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "unknown_ref",
        "missing_review",
        "duplicate_criterion",
        "truncated",
        "offline",
    ],
)
def test_feedback_contract_recovery_and_storage(
    tmp_path: Path, fault: str | None
) -> None:
    async def run() -> None:
        path = tmp_path / "supervisor.sqlite3"
        manager = InterviewSessions(db_path=path, retry_delay=0)
        ident = await completed(manager)
        base = f"/api/interviews/{ident}"
        broken = fault is not None
        calls: list[dict[str, Any]] = []
        gate = asyncio.Event()

        async def provider(request: httpx.Request) -> httpx.Response:
            payload = json.loads(request.content)
            calls.append(payload)
            await gate.wait()
            if broken and fault == "offline":
                raise httpx.ConnectError("private host detail", request=request)
            value = synthesis(payload)
            if broken and fault == "unknown_ref":
                value["strengths"][0]["evidence_ids"] = ["invented"]
            if broken and fault == "missing_review":
                value["reviews"] = []
            if broken and fault == "duplicate_criterion":
                value["reviews"][0]["criteria"][1] = value["reviews"][0]["criteria"][0]
            return httpx.Response(
                200,
                json={
                    "model": "synthetic",
                    "done": True,
                    "done_reason": "length"
                    if broken and fault == "truncated"
                    else "stop",
                    "message": {"role": "assistant", "content": json.dumps(value)},
                },
            )

        gateway = OllamaGateway(
            get_settings(),
            resolver=lambda: "http://synthetic",
            transport=httpx.MockTransport(provider),
        )
        old = app.dependency_overrides.copy()
        app.dependency_overrides.update(
            {get_sessions: lambda: manager, get_ollama_gateway: lambda: gateway}
        )
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                assert (await client.post(base + "/feedback")).status_code == 409
                manager.reflect(ident, ReflectionSubmit(items=[]))
                first = await client.post(base + "/feedback")
                assert first.status_code == 202
                assert first.json()["final_feedback"]["status"] == "generating"
                assert (await client.post(base + "/feedback")).status_code == 202
                await asyncio.sleep(0.02)
                assert len(calls) == 1
                assert (await client.get(base)).json()["status"] == "completed"
                gate.set()
                value = await feedback_settled(client, base)
                assert value["submitted_answers"][0]["text"].startswith("  두 대안")
                if fault:
                    state = value["final_feedback"]
                    assert state["status"] == "error" and state["content"] is None
                    assert state["error"]["retryable"]
                    assert "private" not in state["error"]["message"]
                    assert (await client.get(base)).json()["status"] == "completed"
                    broken = False
                    assert (await client.post(base + "/feedback")).status_code == 202
                    value = await feedback_settled(client, base)
                state = value["final_feedback"]
                assert state["status"] == "ready" and state["error"] is None
                content = state["content"]
                assert content["summary"] and content["next_steps"]
                review = content["reviews"][0]
                assert review["submission_id"] == "a"
                assert review["question_id"] == value["questions"][0]["question_id"]
                assert (
                    review["evidence"][0]["quote"]
                    in value["submitted_answers"][0]["text"]
                )
                assert {c["criterion"] for c in review["criteria"]} == {
                    "specificity",
                    "reasoning",
                    "verification",
                }
                assert value["score"] is None and value["outcome"] == "deferred"
                count = len(calls)
                assert (await client.post(base + "/feedback")).json()[
                    "final_feedback"
                ] == state
                assert len(calls) == count
                export = (await client.get(base + "/export")).json()
                assert (
                    export["feedback_calls"][-1]["response"]["value"]["summary"]
                    == content["summary"]
                )
                from server.evaluation.runtime_review import read_runtime_export

                assert read_runtime_export(json.dumps(export)).interview_id == ident
                assert len(export["model_calls"]) == 2
                assert calls[-1]["truncate"] is False and calls[-1]["shift"] is False
                await manager.close()
                restored = InterviewSessions(db_path=path)
                assert (
                    restored.result(ident).model_dump(mode="json")["final_feedback"]
                    == state
                )
                await restored.close()
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(old)
            await manager.close()

    asyncio.run(run())


class TwoQuestionModel(Model):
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
    from pydantic import ValidationError

    from server.api.contracts import InterviewResult
    from server.supervisor_feedback import request, resolve

    async def run() -> None:
        manager = InterviewSessions()
        config = body(max_regular=2, max_followups=0).model_copy(
            update={"profile_id": profile().profile_id}
        )
        ident = manager.create(profile(), config, TwoQuestionModel()).interview_id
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
        result = manager.reflect(ident, ReflectionSubmit(items=[]))
        req = request(result, profile(), config.config, "multi")
        value = synthesis(req.request.model_dump(mode="json"))
        content = resolve(value, result)
        assert len(content.reviews) == 2
        assert content.reviews[1].evidence[0].quote == result.submitted_answers[1].text
        for fault in ["cross_answer", "duplicate_answer", "leaked_source"]:
            candidate = json.loads(json.dumps(value))
            if fault == "cross_answer":
                candidate["reviews"][0]["evidence_ids"] = candidate["reviews"][1][
                    "evidence_ids"
                ]
            elif fault == "duplicate_answer":
                candidate["reviews"][1] = candidate["reviews"][0]
            else:
                candidate["summary"] = candidate["reviews"][0]["evidence_ids"][0]
            with pytest.raises(ValueError):
                resolve(candidate, result)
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
    from server.api.contracts import FinalFeedbackState
    from server.interview_storage import InterviewStore

    async def run() -> None:
        path = tmp_path / "archive.sqlite3"
        manager = InterviewSessions(db_path=path)
        ident = await completed(manager)
        manager.reflect(ident, ReflectionSubmit(items=[]))
        await manager.close()
        # An abrupt restart can leave the persisted feedback job generating.
        store = InterviewStore(path)
        record = store.load()[ident]
        record.result.final_feedback = FinalFeedbackState(
            status="generating", request_id="old"
        )
        record.feedback_calls = [{"outcome": "pending"}]
        store.save(record)
        archived = InterviewSessions(db_path=path)
        assert archived.get(ident).status == "completed"
        assert archived.result(ident).final_feedback.status == "error"
        assert archived.export(ident)["feedback_calls"][0]["outcome"] == "cancelled"
        archived.generate_feedback(ident, SupervisorModel())
        async with asyncio.timeout(5):
            while archived.result(ident).final_feedback.status == "generating":
                await asyncio.sleep(0)
        assert archived.result(ident).final_feedback.status == "ready"
        await archived.close()
        reopened = InterviewSessions(db_path=path)
        assert reopened.result(ident).final_feedback.status == "ready"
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
