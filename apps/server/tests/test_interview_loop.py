"""Deterministic interview-loop acceptance tests; no real Ollama or resume data."""

import asyncio
import json
from collections import deque
from typing import Any

import pytest
from fde_profile import JobProfile

from conftest import _synthetic_profile
from server.interview_loop import InterviewDecisionError, InterviewLoop
from server.ollama_types import ExperimentRequest, ExperimentResult, ModelConfig

pytestmark = pytest.mark.unit

RESUME = "I integrated the checkout service with a Python adapter."


def basis(kind: str = "jd", ref: str = "E01") -> dict[str, str]:
    return {"kind": kind, "ref": ref}


def question(
    text: str = "How did your Python adapter integrate the service?",
    *,
    bases: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "text": text,
        "intent": "Understand evidence and interface reasoning",
        "bases": bases
        if bases is not None
        else [basis(), basis("resume", "Python adapter")],
    }


def decision(
    action: str,
    *,
    next_question: dict[str, Any] | None,
    quote: str = "Python adapter",
    bases: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "action": action,
        "observed_quote": quote,
        "observation": "The applicant described their integration work.",
        "unknowns": "The verification strategy has not yet been explained.",
        "reason": "Clarify assumptions or explore this implementation.",
        "bases": [basis()] if bases is None else bases,
        "next_question": next_question,
    }


class FakeModel:
    def __init__(self, *outputs: dict[str, Any] | Exception) -> None:
        self.outputs = deque(outputs)
        self.requests: list[ExperimentRequest] = []

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        self.requests.append(body)
        response = self.outputs.popleft()
        if isinstance(response, Exception):
            raise response
        return ExperimentResult(
            request_id=body.request_id,
            value=response,
            content=json.dumps(response),
            thinking=None,
            raw_response={},
        )


def loop(
    model: FakeModel,
    *,
    resume: str = RESUME,
    max_regular: int = 3,
    max_followups: int = 2,
) -> InterviewLoop:
    return InterviewLoop(
        JobProfile.model_validate(_synthetic_profile()),
        resume,
        ModelConfig(model="synthetic", system_prompt="Be concise."),
        model,
        max_regular=max_regular,
        max_followups=max_followups,
    )


def test_opening_uses_both_contexts_with_separate_provenance() -> None:
    model = FakeModel(question())
    engine = loop(model)
    first = asyncio.run(engine.start())
    assert first.question_id == "q1"
    assert first.bundle_id == "b1"
    assert first.kind == "regular"
    assert {b.kind for b in first.bases} == {"jd", "resume"}
    assert engine.regular_count == 1
    assert engine.status == "active"
    request = model.requests[0]
    assert request.request.model == "synthetic"
    assert request.request.messages[0].role == "system"
    assert "not proven work" in request.request.messages[0].content
    context = json.loads(request.request.messages[1].content)["context"]
    assert context["resume_unverified"] == RESUME
    assert context["jd"]["evidence"][0]["id"] == "E01"
    assert context["jd"]["evidence"][0]["statement"] == "Integrate a service"
    assert context["practice_only"]["competencies"][0]["id"] == "integration"
    schema = request.request.format
    assert isinstance(schema, dict)
    properties = schema["properties"]
    assert isinstance(properties, dict)
    assert properties["jd_ref"] and properties["resume_ref"]


def test_positive_deepen_confirm_and_transition_have_traceable_decisions() -> None:
    model = FakeModel(
        question(),
        decision("confirm", next_question=question("What did the interface expose?")),
        decision("deepen", next_question=question("Which tradeoff mattered?")),
        decision(
            "transition", next_question=question("How did you verify the result?")
        ),
        decision("transition", next_question=None),
    )
    engine = loop(model)

    async def scenario() -> None:
        first = await engine.start()
        followup1 = await engine.submit_answer(first.question_id, "s1", RESUME)
        assert followup1 is not None
        assert followup1.kind == "followup"
        assert followup1.bundle_id == "b1"
        followup2 = await engine.submit_answer(followup1.question_id, "s2", RESUME)
        assert followup2 is not None
        assert followup2.kind == "followup"
        assert followup2.bundle_id == "b1"
        second = await engine.submit_answer(followup2.question_id, "s3", RESUME)
        assert second is not None
        assert second.kind == "regular"
        assert second.bundle_id == "b2"
        assert engine.regular_count == 2
        assert engine.followup_count == 0
        assert await engine.submit_answer(second.question_id, "s4", RESUME) is None

    asyncio.run(scenario())
    assert engine.status == "completed"
    assert engine.current_question is None
    assert [d.action for d in engine.decisions] == [
        "confirm",
        "deepen",
        "transition",
        "transition",
    ]
    assert len(engine.answers) == 4
    assert len({answer.submission_id for answer in engine.answers}) == 4
    assert all(d.observed_quote in RESUME for d in engine.decisions)
    assert all(d.bases[0].kind == "jd" for d in engine.decisions)
    assert all(
        d.question_id == answer.question_id
        for d, answer in zip(engine.decisions, engine.answers, strict=True)
    )
    for request in model.requests[1:]:
        task = json.loads(request.request.messages[1].content)["task"]
        assert task["latest_answer"] == RESUME


def test_zero_followups_and_one_regular_question_terminate() -> None:
    model = FakeModel(question(), decision("transition", next_question=None))
    engine = loop(model, max_regular=1, max_followups=0)

    async def scenario() -> None:
        q = await engine.start()
        assert await engine.submit_answer(q.question_id, "s1", RESUME) is None

    asyncio.run(scenario())
    assert engine.status == "completed"
    task = json.loads(model.requests[1].request.messages[1].content)["task"]
    assert task["allowed_actions"] == ["transition"]


@pytest.mark.parametrize(
    "bad",
    [
        question(bases=[basis()]),
        question(bases=[basis("jd", "E99"), basis("resume", "Python adapter")]),
        question(bases=[basis(), basis("resume", "invented experience")]),
        question(text=" "),
    ],
)
def test_invalid_opening_cannot_commit_and_can_retry(bad: dict[str, Any]) -> None:
    model = FakeModel(bad, question())
    engine = loop(model)
    with pytest.raises(InterviewDecisionError):
        asyncio.run(engine.start())
    assert engine.status == "ready"
    assert engine.regular_count == 0
    assert engine.questions == []
    assert asyncio.run(engine.start()).question_id == "q1"


@pytest.mark.parametrize(
    "bad",
    [
        decision("confirm", next_question=question(), quote="not in answer"),
        decision("confirm", next_question=question(), quote=" "),
        decision("confirm", next_question=question(), bases=[basis("jd", "E99")]),
        decision(
            "confirm", next_question=question(bases=[basis("resume", "fabricated")])
        ),
        decision("confirm", next_question=None),
        decision("deepen", next_question=question(text=" ")),
        decision("nonsense", next_question=question()),
    ],
)
def test_invalid_decision_preserves_submittable_question(bad: dict[str, Any]) -> None:
    model = FakeModel(question(), bad, decision("transition", next_question=None))
    engine = loop(model)

    async def scenario() -> None:
        first = await engine.start()
        with pytest.raises(InterviewDecisionError):
            await engine.submit_answer(first.question_id, "s1", RESUME)
        assert engine.current_question == first
        assert engine.answers == []
        assert engine.decisions == []
        assert engine.followup_count == 0
        assert await engine.submit_answer(first.question_id, "s1", RESUME) is None

    asyncio.run(scenario())
    assert engine.status == "completed"


def test_max_regular_and_max_followups_enforced_even_if_model_ignores_limits() -> None:
    model = FakeModel(
        question(),
        decision("confirm", next_question=question()),
        decision("confirm", next_question=question()),
        decision("deepen", next_question=question()),
        decision("transition", next_question=question()),
        decision("transition", next_question=None),
    )
    engine = loop(model, max_regular=1)

    async def scenario() -> None:
        first = await engine.start()
        q2 = await engine.submit_answer(first.question_id, "s1", RESUME)
        assert q2 is not None
        q3 = await engine.submit_answer(q2.question_id, "s2", RESUME)
        assert q3 is not None
        with pytest.raises(InterviewDecisionError, match="Followup limit"):
            await engine.submit_answer(q3.question_id, "s3", RESUME)
        with pytest.raises(InterviewDecisionError, match="Regular question limit"):
            await engine.submit_answer(q3.question_id, "s3", RESUME)
        assert engine.regular_count == 1
        assert engine.followup_count == 2
        assert len(engine.answers) == 2
        assert await engine.submit_answer(q3.question_id, "s3", RESUME) is None

    asyncio.run(scenario())
    assert engine.status == "completed"


def test_rejects_duplicate_or_stale_submission_and_interrupts_without_score() -> None:
    model = FakeModel(question(), decision("confirm", next_question=question()))
    engine = loop(model)

    async def scenario() -> None:
        with pytest.raises(RuntimeError):
            await engine.submit_answer("q1", "s0", RESUME)
        first = await engine.start()
        with pytest.raises(RuntimeError):
            await engine.start()
        with pytest.raises(ValueError, match="active question"):
            await engine.submit_answer("stale", "s1", RESUME)
        with pytest.raises(ValueError):
            await engine.submit_answer(first.question_id, "s1", " ")
        second = await engine.submit_answer(first.question_id, "s1", RESUME)
        assert second is not None
        with pytest.raises(ValueError, match="already used"):
            await engine.submit_answer(second.question_id, "s1", RESUME)
        await engine.interrupt()
        assert engine.status == "interrupted"
        assert engine.current_question is None
        assert len(engine.answers) == 1
        with pytest.raises(RuntimeError):
            await engine.submit_answer(second.question_id, "s2", RESUME)
        with pytest.raises(RuntimeError):
            await engine.interrupt()

    asyncio.run(scenario())


def test_upstream_failure_does_not_commit_transcript() -> None:
    model = FakeModel(question(), RuntimeError("provider unavailable"))
    engine = loop(model)

    async def scenario() -> None:
        first = await engine.start()
        with pytest.raises(RuntimeError, match="provider unavailable"):
            await engine.submit_answer(first.question_id, "s1", RESUME)

    asyncio.run(scenario())
    assert engine.status == "active"
    assert engine.answers == []
    assert engine.decisions == []


def test_model_response_mismatched_request_id_never_commits_state() -> None:
    class WrongRequestModel(FakeModel):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            result = await super().chat(body)
            return result.model_copy(update={"request_id": "wrong-request"})

    engine = loop(WrongRequestModel(question()))
    with pytest.raises(InterviewDecisionError, match="different request ID"):
        asyncio.run(engine.start())
    assert engine.status == "ready"
    assert engine.questions == []


def test_invalid_limits_and_missing_resume_are_rejected() -> None:
    model = FakeModel()
    for regular, followups in [(0, 2), (4, 2), (1, -1), (1, 3)]:
        with pytest.raises(ValueError, match="PoC limits"):
            loop(model, max_regular=regular, max_followups=followups)
    with pytest.raises(ValueError, match="nonempty resume"):
        loop(model, resume="  ")
