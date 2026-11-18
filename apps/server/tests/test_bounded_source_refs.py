"""New generation bounds source references without rewriting accepted history."""

import asyncio
import json
from copy import deepcopy
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError
from test_interview_sessions import body, profile, settled
from test_source_contract import SourceIdModel

from server.api.contracts import AnswerSubmit
from server.evaluation.runtime_review import read_runtime_export
from server.interview_context import context_instruction
from server.interview_loop import _SYSTEM
from server.interview_sessions import InterviewSessions
from server.interview_sources import (
    SOURCE_INSTRUCTION,
    resolve_value,
    source_catalog,
    wire_model,
)
from server.ollama_types import ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit
RESUME = "\n".join(f"합성 경력 {i}: 검증 조건을 기록했습니다." for i in range(1, 8))
ANSWER = "비교 조건과 검증 결과를 구분해 설명했습니다."


def decision(ids: list[str]) -> dict[str, Any]:
    return {
        "action": "transition",
        "answer_ref": "answer:A1",
        "observation": "비교 조건을 설명했습니다.",
        "unknowns": "실제 결과는 미확인입니다.",
        "reason": "현재 주제를 마칩니다.",
        "basis_ids": ids,
        "next_question": None,
    }


def test_bounded_schema_and_runtime_accept_six_unique_and_reject_repetition() -> None:
    catalog = source_catalog(profile(), RESUME, ANSWER)
    refs = [key for key, value in catalog.items() if value["kind"] != "answer"]
    schema = wire_model(
        catalog, decision=True, terminal=True, bounded=True
    ).model_json_schema()
    bounds = schema["properties"]["basis_ids"]
    assert bounds["minItems"] == 1 and bounds["maxItems"] == 6
    assert bounds["uniqueItems"] is True
    good = decision(refs[:6])
    assert Draft202012Validator(schema).is_valid(good)
    assert len(resolve_value(good, catalog, decision=True, bounded=True)["bases"]) == 6
    for bad in [decision([refs[0]] * 2), decision(refs[:7]), decision([])]:
        assert not Draft202012Validator(schema).is_valid(bad)
        with pytest.raises(ValidationError):
            resolve_value(bad, catalog, decision=True, bounded=True)
    legacy = resolve_value(decision([refs[0]] * 150), catalog, decision=True)
    assert len(legacy["bases"]) == 150


class RefsModel(SourceIdModel):
    def __init__(self, mode: str = "six") -> None:
        super().__init__()
        self.mode = mode

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        result = await super().chat(body)
        payload = json.loads(body.request.messages[-1].content)
        if payload["task"]["operation"] == "opening":
            return result
        refs = [
            key
            for key, value in payload["context"]["source_catalog"].items()
            if value["kind"] != "answer"
        ]
        ids = (
            refs[:6]
            if self.mode == "six"
            else refs[:7]
            if self.mode == "seven"
            else [refs[0]] * 150
        )
        value = decision(ids)
        content = json.dumps(value, ensure_ascii=False)
        return result.model_copy(
            update={
                "value": value,
                "content": content,
                "raw_response": {"message": {"content": content}},
            }
        )


async def completed_export() -> dict[str, Any]:
    manager, model = InterviewSessions(retry_delay=0), RefsModel()
    config = body(max_regular=1, max_followups=0).model_copy(
        update={
            "profile_id": profile().profile_id,
            "materials_text": RESUME,
        }
    )
    first = manager.create(profile(), config, model)
    ready = await settled(manager, first.interview_id)
    assert ready.current_question is not None
    manager.submit(
        first.interview_id,
        AnswerSubmit(
            submission_id="answer",
            question_id=ready.current_question.question_id,
            text=ANSWER,
            input_mode="manual",
        ),
    )
    assert (await settled(manager, first.interview_id)).status == "completed"
    exported = manager.export(first.interview_id)
    await manager.close()
    return exported


def test_new_requests_use_bounded_contract_and_export_review_retains_raw() -> None:
    async def run() -> None:
        exported = await completed_export()
        call = exported["model_calls"][-1]
        schema = call["request"]["request"]["format"]
        assert schema["properties"]["basis_ids"]["maxItems"] == 6
        assert schema["properties"]["basis_ids"]["uniqueItems"] is True
        raw = call["response"]["raw_response"]["message"]["content"]
        assert len(json.loads(raw)["basis_ids"]) == 6
        original = deepcopy(exported)
        read_runtime_export(json.dumps(exported, ensure_ascii=False))
        assert exported == original

    asyncio.run(run())


@pytest.mark.parametrize("mode", ["seven", "repeat"])
def test_invalid_new_refs_preserve_answer_and_explicit_retry_can_recover(
    mode: str,
) -> None:
    async def run() -> None:
        manager, model = InterviewSessions(retry_delay=0), RefsModel(mode)
        config = body(max_regular=1, max_followups=0).model_copy(
            update={
                "profile_id": profile().profile_id,
                "materials_text": RESUME,
            }
        )
        first = manager.create(profile(), config, model)
        ready = await settled(manager, first.interview_id)
        assert ready.current_question is not None
        manager.submit(
            first.interview_id,
            AnswerSubmit(
                submission_id="answer",
                question_id=ready.current_question.question_id,
                text=ANSWER,
                input_mode="manual",
            ),
        )
        rejected = await settled(manager, first.interview_id)
        assert (
            rejected.last_error is not None
            and rejected.last_error.code == "invalid_output"
        )
        assert len(rejected.submitted_answers) == 1 and not rejected.decisions
        exported = manager.export(first.interview_id)
        assert len(exported["model_calls"][-1]["response"]["value"]["basis_ids"]) == (
            7 if mode == "seven" else 150
        )
        model.mode = "six"
        manager.retry(first.interview_id)
        completed = await settled(manager, first.interview_id)
        assert completed.status == "completed" and len(completed.submitted_answers) == 1
        assert len(completed.decisions) == 1
        await manager.close()

    asyncio.run(run())


def test_legacy_repeated_refs_remain_reviewable_without_mutating_the_capture() -> None:
    async def run() -> None:
        exported = await completed_export()
        config = exported["configuration"]
        for call in exported["model_calls"]:
            request = call["request"]["request"]
            payload = json.loads(request["messages"][-1]["content"])
            task = payload["task"]
            is_decision = task["operation"] != "opening"
            request["messages"][0]["content"] = (
                _SYSTEM
                + SOURCE_INSTRUCTION
                + context_instruction(config["context_policy"])
                + "\nAdditional interviewer style (not evidence):\n"
                + config["config"]["system_prompt"]
            )
            catalog = source_catalog(profile(), RESUME, task.get("latest_answer", ""))
            request["format"] = wire_model(
                catalog, decision=is_decision, terminal=is_decision
            ).model_json_schema()
            if is_decision:
                request["format"]["properties"]["action"]["enum"] = task[
                    "allowed_actions"
                ]
                value = decision(["jd:E01"] * 150)
                content = json.dumps(value, ensure_ascii=False)
                call["response"].update(
                    value=value,
                    content=content,
                    raw_response={"message": {"content": content}},
                )
        bases = [{"kind": "jd", "ref": "E01"}] * 150
        for view in (exported["result"], exported["snapshot"]):
            view["decisions"][0]["bases"] = deepcopy(bases)
        original = deepcopy(exported)
        read_runtime_export(json.dumps(exported, ensure_ascii=False))
        assert exported == original

    asyncio.run(run())


@pytest.mark.parametrize(
    "mutation",
    ["remove_max", "max_seven", "remove_unique", "unique_false", "downgrade_prompt"],
)
def test_review_rejects_partial_or_tampered_bounded_protocol(mutation: str) -> None:
    async def run() -> None:
        exported = await completed_export()
        request = exported["model_calls"][-1]["request"]["request"]
        bounds = request["format"]["properties"]["basis_ids"]
        if mutation == "remove_max":
            bounds.pop("maxItems", None)
        elif mutation == "max_seven":
            bounds["maxItems"] = 7
        elif mutation == "remove_unique":
            bounds.pop("uniqueItems", None)
        elif mutation == "unique_false":
            bounds["uniqueItems"] = False
        else:
            config = exported["configuration"]
            request["messages"][0]["content"] = (
                _SYSTEM
                + SOURCE_INSTRUCTION
                + context_instruction(config["context_policy"])
                + "\nAdditional interviewer style (not evidence):\n"
                + config["config"]["system_prompt"]
            )
        with pytest.raises(ValueError):
            read_runtime_export(json.dumps(exported, ensure_ascii=False))

    asyncio.run(run())
