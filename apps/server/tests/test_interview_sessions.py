"""Public runtime behavior with synthetic profiles and a controllable model."""

import asyncio
import json
from typing import Any

import pytest
from conftest import _synthetic_profile
from fde_profile import JobProfile

from server.api.contracts import (
    AnswerSubmit,
    InterviewCreate,
    InterviewSnapshot,
    ReflectionSubmit,
)
from server.interview_sessions import InterviewOperationError, InterviewSessions
from server.ollama_types import ExperimentRequest, ExperimentResult, ModelConfig

pytestmark = pytest.mark.unit


class Model:
    def __init__(self) -> None:
        self.requests: list[ExperimentRequest] = []
        self.gate: asyncio.Event | None = None
        self.fail = False

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        self.requests.append(body)
        if self.gate is not None:
            await self.gate.wait()
        if self.fail:
            raise ValueError("private provider payload must not leak")
        payload = json.loads(body.request.messages[-1].content)
        context, task = payload["context"], payload["task"]
        basis = {"kind": "jd", "ref": context["jd"]["evidence"][0]["id"]}
        if task["operation"] == "opening":
            value = {
                "text": "통합 방식을 선택한 이유를 설명해 주세요.",
                "intent": "대안 선택 근거 확인",
                "bases": [
                    basis,
                    {"kind": "resume", "ref": context["resume_unverified"]},
                ],
            }
        else:
            value = {
                "action": "transition",
                "observed_quote": task["latest_answer"][:5],
                "observation": "선택한 기준을 설명했습니다.",
                "unknowns": "측정 조건은 미확인입니다.",
                "reason": "현재 주제를 마칩니다.",
                "bases": [basis],
                "next_question": None,
            }
        return ExperimentResult(
            request_id=body.request_id,
            value=value,
            content=json.dumps(value, ensure_ascii=False),
            raw_response={"message": {"content": json.dumps(value)}},
        )


def body(**extra: Any) -> InterviewCreate:
    return InterviewCreate(
        profile_id="synthetic",
        materials_text="합성 통합 경험",
        config=ModelConfig(model="synthetic"),
        creation_id="create-one",
        pre_reflections=["대안 선택 이유를 설명할 수 있는가"],
        **extra,
    )


def profile() -> JobProfile:
    return JobProfile.model_validate(_synthetic_profile())


async def settled(manager: InterviewSessions, ident: str) -> InterviewSnapshot:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + 5.0
    while True:
        value = manager.get(ident)
        if value.status != "generating":
            return value
        if loop.time() >= deadline:
            raise AssertionError("generation did not settle")
        await asyncio.sleep(0.005)


def test_creation_returns_generating_then_uses_jd_and_exact_materials() -> None:
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        model.gate = asyncio.Event()
        first = manager.create(profile(), body(), model)
        assert first.status == "generating"
        assert (
            manager.create(profile(), body(), model).interview_id == first.interview_id
        )
        await asyncio.sleep(0)
        assert len(model.requests) == 1
        payload = json.loads(model.requests[0].request.messages[-1].content)
        assert payload["context"]["resume_unverified"] == "합성 통합 경험"
        assert payload["context"]["jd"]["evidence"]
        model.gate.set()
        ready = await settled(manager, first.interview_id)
        assert ready.current_question is not None
        assert ready.status == "ready" and ready.current_question
        assert ready.questions[0].intent
        assert {b.kind for b in ready.questions[0].bases} == {"jd", "resume"}
        assert ready.question_deadline is None

    asyncio.run(scenario())


def test_exact_submission_duplicate_delivery_and_result_reflection_export() -> None:
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        created = manager.create(profile(), body(), model)
        ready = await settled(manager, created.interview_id)
        assert ready.current_question is not None
        answer = AnswerSubmit(
            submission_id="answer-one",
            question_id=ready.current_question.question_id,
            text="  비용을 비교했습니다.\n",
            input_mode="manual",
        )
        sent = manager.submit(created.interview_id, answer)
        assert sent.status == "generating"
        assert sent.submitted_answers[0].text == answer.text
        manager.submit(created.interview_id, answer)
        completed = await settled(manager, created.interview_id)
        manager.submit(created.interview_id, answer)
        assert completed.status == "completed"
        assert len(model.requests) == 2
        result = manager.result(created.interview_id)
        assert result.score is None and result.feedback is None
        assert result.decisions[0].submission_id == "answer-one"
        assert result.pre_reflections == body().pre_reflections
        changed = answer.model_copy(update={"text": "다른 답변"})
        with pytest.raises(InterviewOperationError):
            manager.submit(created.interview_id, changed)
        reflected = manager.reflect(
            created.interview_id,
            ReflectionSubmit.model_validate(
                dict(
                    items=[
                        {
                            "text": "비교한 비용의 범위를 설명할 필요가 있다",
                            "submission_id": "answer-one",
                            "was_known": False,
                            "useful": True,
                        }
                    ]
                )
            ),
        )
        assert reflected.reflections[0].was_known is False
        exported = manager.export(created.interview_id)
        assert exported["materials_text"] == body().materials_text
        assert len(exported["model_calls"]) == 2
        assert exported["model_calls"][0]["request"]["request"]["format"]
        assert exported["model_calls"][0]["response"]["raw_response"]
        assert exported["result"]["reflections"]
        assert exported["evaluation_status"] == "ungraded"

    asyncio.run(scenario())


def test_interruption_cancels_pending_generation_and_preserves_confirmed_answer() -> (
    None
):
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        first = manager.create(profile(), body(), model)
        ready = await settled(manager, first.interview_id)
        assert ready.current_question is not None
        model.gate = asyncio.Event()
        sent = manager.submit(
            first.interview_id,
            AnswerSubmit(
                submission_id="s",
                question_id=ready.current_question.question_id,
                text="이미 전송한 합성 답변",
                input_mode="external_transcription",
            ),
        )
        await asyncio.sleep(0)
        stopped = manager.interrupt(first.interview_id)
        assert stopped.status == "interrupted"
        assert stopped.current_question is None
        assert stopped.submitted_answers[0].text == sent.submitted_answers[0].text
        model.gate.set()
        await asyncio.sleep(0)
        assert manager.get(first.interview_id).status == "interrupted"
        assert manager.result(first.interview_id).outcome == "interrupted"
        assert manager.interrupt(first.interview_id).status == "interrupted"

    asyncio.run(scenario())


def test_stale_answers_unknown_reflections_and_failed_generation_are_safe() -> None:
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        first = manager.create(profile(), body(), model)
        ready = await settled(manager, first.interview_id)
        assert ready.current_question is not None
        with pytest.raises(InterviewOperationError):
            manager.submit(
                first.interview_id,
                AnswerSubmit(
                    submission_id="s",
                    question_id="wrong",
                    text="답변",
                    input_mode="manual",
                ),
            )
        assert not manager.get(first.interview_id).submitted_answers
        model.fail = True
        manager.submit(
            first.interview_id,
            AnswerSubmit(
                submission_id="s",
                question_id=ready.current_question.question_id,
                text="확정된 답변",
                input_mode="manual",
            ),
        )
        failed = await settled(manager, first.interview_id)
        assert failed.status == "interrupted" and failed.last_error
        assert "private" not in failed.last_error.message
        assert failed.submitted_answers[0].text == "확정된 답변"
        with pytest.raises(InterviewOperationError):
            manager.reflect(
                first.interview_id,
                ReflectionSubmit.model_validate(
                    dict(
                        items=[
                            {
                                "text": "회고",
                                "submission_id": "missing",
                                "was_known": False,
                                "useful": True,
                            }
                        ]
                    )
                ),
            )

    asyncio.run(scenario())


def test_returned_views_cannot_modify_saved_evidence_or_reflection() -> None:
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        created = manager.create(profile(), body(), model)
        ready = await settled(manager, created.interview_id)
        assert ready.current_question is not None
        reference = ready.questions[0].bases[0].ref
        ready.questions[0].bases[0].ref = "changed"
        assert manager.get(created.interview_id).questions[0].bases[0].ref == reference
        manager.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="s",
                question_id=ready.current_question.question_id,
                text="합성 답변",
                input_mode="manual",
            ),
        )
        await settled(manager, created.interview_id)
        reflected = manager.reflect(
            created.interview_id,
            ReflectionSubmit.model_validate(
                {
                    "items": [
                        {
                            "text": "원래 회고",
                            "submission_id": "s",
                            "was_known": False,
                            "useful": True,
                        }
                    ]
                }
            ),
        )
        reflected.reflections[0].text = "changed"
        assert manager.result(created.interview_id).reflections[0].text == "원래 회고"

    asyncio.run(scenario())


def test_provider_ignoring_cancellation_cannot_commit_a_late_decision() -> None:
    class LateModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            if self.gate is not None:
                try:
                    await self.gate.wait()
                except asyncio.CancelledError:
                    await self.gate.wait()
            return await super().chat(body)

    async def scenario() -> None:
        manager, model = InterviewSessions(), LateModel()
        created = manager.create(profile(), body(), model)
        ready = await settled(manager, created.interview_id)
        assert ready.current_question is not None
        model.gate = asyncio.Event()
        manager.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="s",
                question_id=ready.current_question.question_id,
                text="확정 답변",
                input_mode="manual",
            ),
        )
        await asyncio.sleep(0)
        manager.interrupt(created.interview_id)
        await asyncio.sleep(0)
        model.gate.set()
        for _ in range(10):
            await asyncio.sleep(0)
        record = manager.export(created.interview_id)
        assert record["snapshot"]["status"] == "interrupted"
        assert record["result"]["decisions"] == []
        assert record["model_calls"][-1]["outcome"] == "cancelled"
        assert len(record["snapshot"]["submitted_answers"]) == 1
        await manager.close()

    asyncio.run(scenario())


def test_previous_sessions_remain_listed_after_starting_another_jd() -> None:
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        first = manager.create(profile(), body(), model)
        await settled(manager, first.interview_id)
        manager.interrupt(first.interview_id)
        second = manager.create(
            profile(),
            body().model_copy(update={"creation_id": "another-create"}),
            model,
        )
        await settled(manager, second.interview_id)
        records = manager.list()
        assert [item.interview_id for item in records] == [
            second.interview_id,
            first.interview_id,
        ]
        assert records[1].status == "interrupted"
        assert manager.export(first.interview_id)["interview_id"] == first.interview_id
        await manager.close()

    asyncio.run(scenario())


def test_generation_schema_excludes_actions_and_questions_beyond_session_limits() -> (
    None
):
    async def scenario() -> None:
        manager, model = InterviewSessions(), Model()
        created = manager.create(profile(), body(max_regular=1, max_followups=0), model)
        ready = await settled(manager, created.interview_id)
        assert ready.current_question is not None
        manager.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="bounded",
                question_id=ready.current_question.question_id,
                text="합성 답변",
                input_mode="manual",
            ),
        )
        completed = await settled(manager, created.interview_id)
        schema = model.requests[-1].request.format
        assert isinstance(schema, dict)
        properties = schema["properties"]
        assert isinstance(properties, dict)
        action = properties["action"]
        assert isinstance(action, dict)
        assert action["enum"] == ["transition"]
        assert properties["next_question"] == {"type": "null"}
        assert completed.status == "completed"
        await manager.close()

    asyncio.run(scenario())
