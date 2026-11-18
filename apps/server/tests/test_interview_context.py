"""Lossless source references reduce duplicate text without summarizing answers."""

import asyncio
import json
from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError
from test_interview_sessions import body, profile, settled

from server.api.contracts import AnswerSubmit, InterviewCreate
from server.evaluation.runtime_review import read_runtime_export
from server.interview_context import expand_source_refs, project_context
from server.interview_loop import InterviewLoop
from server.interview_sessions import InterviewSessions
from server.interview_sources import model_sources, source_catalog
from server.ollama_types import ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit
RESUME = "  합성 원문💡입니다.\r\n\r\n\t다음 합성 경력입니다.  \n" + "합성 긴 줄 " * 100


def full_context() -> dict[str, Any]:
    loop = InterviewLoop(profile(), RESUME, body().config, Model())
    context = loop._context()
    context["transcript"] = [
        {
            "question_id": f"q{i}",
            "question": f"합성 질문 {i}",
            "answer": f"  이전 답변 {i}\n" + ("원문💡 " * 200),
        }
        for i in range(1, 9)
    ]
    return context


def test_projection_round_trips_every_character_without_mutating_inputs() -> None:
    context = full_context()
    catalog = source_catalog(profile(), RESUME, "  최신 답변\r\n그대로💡  ")
    old_context, old_catalog = deepcopy(context), deepcopy(catalog)
    full = project_context(context, catalog, "full")
    compact = project_context(context, catalog, "source_refs_v1")
    assert context == old_context and catalog == old_catalog
    assert full == {**context, "source_catalog": model_sources(catalog)}
    assert compact["context_policy"] == "source_refs_v1"
    assert expand_source_refs(compact) == full
    assert compact["transcript"] == context["transcript"]
    assert compact["practice_only"] == context["practice_only"]
    assert compact["source_catalog"] == full["source_catalog"]
    assert all("statement" not in e for e in compact["jd"]["evidence"])
    assert len(json.dumps(compact, ensure_ascii=False)) < len(
        json.dumps(full, ensure_ascii=False)
    )


@pytest.mark.parametrize("mutation", ["resume_id", "resume_gap", "jd_id", "catalog"])
def test_tampered_reference_projection_is_not_silently_expanded(mutation: str) -> None:
    compact = project_context(
        full_context(), source_catalog(profile(), RESUME), "source_refs_v1"
    )
    if mutation == "resume_id":
        compact["resume_unverified"]["source_ids"][0] = "resume:absent"
    elif mutation == "resume_gap":
        compact["resume_unverified"]["gaps"][0] = "invented text"
    elif mutation == "jd_id":
        compact["jd"]["evidence"][0]["source_id"] = "jd:absent"
    else:
        compact["source_catalog"]["resume:R1"]["kind"] = "jd"
    with pytest.raises(ValueError):
        expand_source_refs(compact)


def test_unknown_policy_rejected_and_old_create_defaults_full() -> None:
    assert body().context_policy == "full"
    legacy = body().model_dump(exclude={"context_policy"})
    assert InterviewCreate.model_validate(legacy).context_policy == "full"
    with pytest.raises(ValidationError):
        InterviewCreate.model_validate({**legacy, "context_policy": "hidden_summary"})
    with pytest.raises(ValueError):
        project_context(full_context(), source_catalog(profile(), RESUME), "unknown")  # type: ignore[arg-type]


class Model:
    def __init__(self) -> None:
        self.requests: list[ExperimentRequest] = []

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        self.requests.append(body)
        payload = json.loads(body.request.messages[-1].content)
        limits, task = payload["context"]["limits"], payload["task"]
        number = len(payload["context"]["transcript"]) + 1
        question = {
            "text": f"합성 질문 {number}: 구현의 검증 근거를 설명해 주세요.",
            "intent": "합성 근거 확인",
            "jd_ref": "jd:E01",
            "resume_ref": "resume:R1",
        }
        value: dict[str, Any]
        if task["operation"] == "opening":
            value = question
        else:
            followups, regular = limits["followup_count"], limits["regular_count"]
            value = {
                "action": "deepen" if followups < 2 else "transition",
                "answer_ref": "answer:A1",
                "observation": "합성 답변의 근거를 관찰했습니다.",
                "unknowns": "검증 조건은 미확인입니다.",
                "reason": "같은 합성 문맥의 추가 근거를 확인합니다.",
                "basis_ids": ["jd:E01"],
                "next_question": question if followups < 2 or regular < 3 else None,
            }
        content = json.dumps(value, ensure_ascii=False)
        return ExperimentResult(
            request_id=body.request_id,
            value=value,
            content=content,
            raw_response={"message": {"content": content}},
        )


def runtime_export(policy: str = "source_refs_v1") -> tuple[dict[str, Any], Model]:
    async def run() -> tuple[dict[str, Any], Model]:
        manager, model = InterviewSessions(), Model()
        config = InterviewCreate.model_validate(
            {
                **body().model_dump(),
                "profile_id": profile().profile_id,
                "materials_text": RESUME,
                "context_policy": policy,
            }
        )
        created = manager.create(profile(), config, model)
        ready = await settled(manager, created.interview_id)
        for i in range(9):
            assert ready.current_question
            manager.submit(
                created.interview_id,
                AnswerSubmit(
                    submission_id=f"s{i}",
                    question_id=ready.current_question.question_id,
                    text=f"  합성 확정 답변 {i}\r\n" + "긴 이전 답변💡 " * 80,
                    input_mode="manual",
                ),
            )
            ready = await settled(manager, created.interview_id)
        assert ready.status == "completed"
        exported = manager.export(created.interview_id)
        await manager.close()
        return exported, model

    return asyncio.run(run())


def test_live_compact_requests_keep_latest_and_full_prior_answers_and_review() -> None:
    exported, model = runtime_export()
    assert len(model.requests) == 10
    request = model.requests[-1].request
    payload = json.loads(request.messages[-1].content)
    assert payload["context"]["context_policy"] == "source_refs_v1"
    assert "Context projection source_refs_v1" in request.messages[0].content
    assert request.truncate is False and request.shift is False
    assert (
        payload["task"]["latest_answer"]
        == exported["result"]["submitted_answers"][-1]["text"]
    )
    assert len(payload["context"]["transcript"]) == 9
    for index, item in enumerate(payload["context"]["transcript"][:-1]):
        assert item["answer"] == exported["result"]["submitted_answers"][index]["text"]
    assert payload["context"]["transcript"][-1]["answer"] is None
    read_runtime_export(json.dumps(exported, ensure_ascii=False))


@pytest.mark.parametrize(
    "mutation",
    [
        "resume_id",
        "resume_gap",
        "jd_id",
        "catalog",
        "prior_answer",
        "latest_answer",
        "policy",
    ],
)
def test_review_rejects_compact_context_tampering(mutation: str) -> None:
    exported, _ = runtime_export()
    call = exported["model_calls"][-1]
    message = call["request"]["request"]["messages"][-1]
    payload = json.loads(message["content"])
    if mutation == "resume_id":
        payload["context"]["resume_unverified"]["source_ids"][0] = "resume:absent"
    elif mutation == "resume_gap":
        payload["context"]["resume_unverified"]["gaps"][0] = "\nchanged"
    elif mutation == "jd_id":
        payload["context"]["jd"]["evidence"][0]["source_id"] = "jd:absent"
    elif mutation == "catalog":
        payload["context"]["source_catalog"]["resume:R1"]["text"] = "changed"
    elif mutation == "prior_answer":
        payload["context"]["transcript"][0]["answer"] = "changed"
    elif mutation == "latest_answer":
        payload["task"]["latest_answer"] = "changed"
    else:
        exported["configuration"]["context_policy"] = "full"
    message["content"] = json.dumps(payload, ensure_ascii=False)
    with pytest.raises(ValueError):
        read_runtime_export(json.dumps(exported, ensure_ascii=False))


def test_full_policy_legacy_export_still_passes_review() -> None:
    exported, model = runtime_export("full")
    assert (
        "context_policy"
        not in json.loads(model.requests[-1].request.messages[-1].content)["context"]
    )
    read_runtime_export(json.dumps(exported, ensure_ascii=False))


def test_resumed_compact_interview_keeps_its_projection_policy(tmp_path: Any) -> None:
    async def run() -> None:
        db = tmp_path / "compact.sqlite3"
        first = InterviewSessions(db_path=db)
        config = InterviewCreate.model_validate(
            {
                **body().model_dump(),
                "profile_id": profile().profile_id,
                "materials_text": RESUME,
                "context_policy": "source_refs_v1",
            }
        )
        created = first.create(profile(), config, Model())
        ready = await settled(first, created.interview_id)
        assert ready.current_question
        first.interrupt(created.interview_id)
        await first.close()
        second, model = InterviewSessions(db_path=db), Model()
        resumed = second.resume(created.interview_id, "resume-compact", model)
        assert resumed.current_question
        second.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="after-resume",
                question_id=resumed.current_question.question_id,
                text="  재개 뒤 원문 답변💡\n",
                input_mode="manual",
            ),
        )
        await settled(second, created.interview_id)
        context = json.loads(model.requests[0].request.messages[-1].content)["context"]
        assert context["context_policy"] == "source_refs_v1"
        assert expand_source_refs(context)["resume_unverified"] == RESUME
        second.interrupt(created.interview_id)
        await second.close()

    asyncio.run(run())
