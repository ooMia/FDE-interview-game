"""Actual runtime exports become source-preserving, unlabeled review packets."""

import asyncio
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit
from server.evaluation.collection import read_study
from server.interview_sessions import InterviewSessions

pytestmark = pytest.mark.integration


def runtime_export() -> dict[str, Any]:
    async def scenario() -> dict[str, Any]:
        manager = InterviewSessions()
        created = manager.create(
            profile(),
            body().model_copy(update={"profile_id": profile().profile_id}),
            Model(),
        )
        ready = await settled(manager, created.interview_id)
        assert ready.current_question
        manager.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="answer",
                question_id=ready.current_question.question_id,
                text="  비용💡을 비교했습니다.\n",
                input_mode="manual",
            ),
        )
        await settled(manager, created.interview_id)
        exported = manager.export(created.interview_id)
        await manager.close()
        return exported

    return asyncio.run(scenario())


def build(data: dict[str, Any], **kwargs: Any) -> Any:
    from server.evaluation.runtime_review import build_study

    return build_study(
        json.dumps(data, ensure_ascii=False),
        study_id="runtime-qa",
        rubric_version="runtime-review-v1",
        source_origin="synthetic",
        **kwargs,
    )


def test_actual_export_becomes_source_only_review_with_no_inferred_labels() -> None:
    data = runtime_export()
    original = deepcopy(data)
    study = build(data)
    assert data == original
    assert study.source_origin == "synthetic" and study.target_dataset_hash is None
    assert len(study.items) == 8
    rules = {i.rule_id for i in study.items}
    assert rules == {
        "relevant",
        "context_aware",
        "open",
        "non_redundant",
        "grounded",
        "non_deficit_seeking",
        "observation_supported",
        "no_unsupported_deficit",
    }
    assert all(a.kind in {"frame", "resume", "transcript"} for a in study.artifacts)
    assert not any(a.kind in {"gold", "judge", "model"} for a in study.artifacts)
    assert not any("label" in i.model_dump() for i in study.items)
    assert "raw_job_description" in study.guideline
    sources = {a.artifact_id: a.text for a in study.artifacts}
    assert data["materials_text"] in sources.values()
    decision = next(i for i in study.items if i.rule_id == "observation_supported")
    assert any("  비용💡을 비교했습니다.\\n" in sources[s] for s in decision.source_ids)
    opening = next(i for i in study.items if i.rule_id == "relevant")
    assert not any("비용💡" in sources[s] for s in opening.source_ids)


def test_explicit_raw_jd_preserves_text_without_relabeling_profile_summary() -> None:
    raw = "  합성 공고 원문\nIntegrate a service.\n"
    study = build(runtime_export(), job_description_text=raw)
    jd = [a for a in study.artifacts if a.kind == "job_description"]
    assert len(jd) == 1 and jd[0].text == raw
    assert all(jd[0].artifact_id in i.source_ids for i in study.items)


@pytest.mark.parametrize(
    "mutation",
    [
        "materials",
        "profile",
        "result_id",
        "answers",
        "duplicate_question",
        "quote",
        "missing_call",
        "response_id",
        "call_value",
    ],
)
def test_inconsistent_export_never_becomes_review_material(mutation: str) -> None:
    data = runtime_export()
    if mutation == "materials":
        data["materials_text"] = "private mismatch"
    elif mutation == "profile":
        data["snapshot"]["profile_id"] = "other"
    elif mutation == "result_id":
        data["result"]["interview_id"] = "other"
    elif mutation == "answers":
        data["result"]["submitted_answers"][0]["text"] = "changed"
    elif mutation == "duplicate_question":
        data["snapshot"]["questions"].append(deepcopy(data["snapshot"]["questions"][0]))
        data["result"]["questions"] = data["snapshot"]["questions"]
    elif mutation == "quote":
        data["result"]["decisions"][0]["observed_quote"] = "absent"
    elif mutation == "missing_call":
        data["model_calls"] = data["model_calls"][:1]
    elif mutation == "response_id":
        data["model_calls"][-1]["response"]["request_id"] = "other"
    elif mutation == "call_value":
        data["model_calls"][-1]["response"]["value"]["action"] = "deepen"
    with pytest.raises(ValueError):
        build(data)


def test_duplicate_json_keys_rejected_without_echoing_private_input() -> None:
    from server.evaluation.runtime_review import build_study

    text = json.dumps(runtime_export())
    text = text[:-1] + ', "materials_text": "private applicant payload"}'
    with pytest.raises(ValueError) as caught:
        build_study(text, study_id="s", rubric_version="r", source_origin="synthetic")
    assert "private applicant payload" not in str(caught.value)


def command(source: Path, destination: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "server.evaluation.runtime_review",
            str(source),
            str(destination),
            "--study-id",
            "runtime-qa",
            "--rubric-version",
            "runtime-review-v1",
            "--source-origin",
            "synthetic",
            "--reviewers",
            "a",
            "b",
            "--adjudicator",
            "c",
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_packet_is_compatible_and_preserves_exact_export_bytes(
    tmp_path: Path,
) -> None:
    import hashlib

    source, destination = tmp_path / "export.json", tmp_path / "packet"
    source.write_text(json.dumps(runtime_export(), ensure_ascii=False, indent=3) + "\n")
    result = command(source, destination)
    assert result.returncode == 0, result.stderr
    assert (destination / "runtime-export.json").read_bytes() == source.read_bytes()
    study = read_study((destination / "study.json").read_text())
    manifest = json.loads((destination / "manifest.json").read_text())
    assert (
        manifest["runtime_export_sha256"]
        == hashlib.sha256(source.read_bytes()).hexdigest()
    )
    assert manifest["evaluation_status"] == "ungraded"
    assert manifest["human_validated_claim"] is False
    assert "semantic_atomization_and_judgments" in manifest["missing_evaluation_inputs"]
    assert len(manifest["item_bindings"]) == len(study.items)
    assert (destination / "reviewer-a.csv").exists()
    preserved = (destination / "study.json").read_bytes()
    assert command(source, destination).returncode == 3
    assert (destination / "study.json").read_bytes() == preserved


def test_cli_bad_source_creates_no_partial_packet_or_private_error(
    tmp_path: Path,
) -> None:
    source, destination = tmp_path / "bad.json", tmp_path / "packet"
    source.write_text('{"materials_text":"private applicant payload"}')
    result = command(source, destination)
    assert result.returncode == 3
    assert not destination.exists()
    assert "private applicant payload" not in result.stdout + result.stderr


@pytest.mark.parametrize(
    "mutation", ["request_resume", "request_model", "extra_question", "empty_session"]
)
def test_export_context_and_every_generated_question_must_match_model_capture(
    mutation: str,
) -> None:
    data = runtime_export()
    build(data)  # Mutations below start from an accepted complete export.
    if mutation == "request_resume":
        message = data["model_calls"][0]["request"]["request"]["messages"][-1]
        payload = json.loads(message["content"])
        payload["context"]["resume_unverified"] = "different resume"
        message["content"] = json.dumps(payload)
    elif mutation == "request_model":
        data["model_calls"][0]["request"]["request"]["model"] = "different model"
    elif mutation == "extra_question":
        extra = deepcopy(data["snapshot"]["questions"][0])
        extra["question_id"] = "invented"
        data["snapshot"]["questions"].append(extra)
        data["result"]["questions"] = data["snapshot"]["questions"]
    elif mutation == "empty_session":
        data["snapshot"]["questions"] = []
        data["result"]["questions"] = []
    with pytest.raises(ValueError):
        build(data)


def test_interrupted_record_does_not_turn_rejected_model_output_into_candidates() -> (
    None
):
    data = runtime_export()
    data["snapshot"]["status"] = "interrupted"
    data["result"]["outcome"] = "interrupted"
    data["result"]["decisions"] = []
    data["model_calls"][-1]["response"]["value"]["observation"] = "REJECTED CANDIDATE"
    study = build(data)
    assert len(study.items) == 6
    assert all("REJECTED CANDIDATE" not in i.candidate for i in study.items)


def test_nonterminal_export_cannot_be_presented_as_finished_review() -> None:
    data = runtime_export()
    data["snapshot"]["status"] = "generating"
    with pytest.raises(ValueError):
        build(data)


def test_followup_context_contains_only_prior_answers_and_decision_turn() -> None:
    from server.ollama_types import ExperimentRequest, ExperimentResult

    class TwoTurnModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            response = await super().chat(body)
            task = json.loads(body.request.messages[-1].content)["task"]
            if (
                task["operation"] == "observe_and_decide"
                and task["active_question_id"] == "q1"
            ):
                value = deepcopy(response.value)
                assert isinstance(value, dict)
                value["action"] = "deepen"
                value["next_question"] = {
                    "text": "그 비용 기준의 범위를 설명해 주세요.",
                    "intent": "선택 근거 심화",
                    "bases": [{"kind": "jd", "ref": "E01"}],
                }
                return ExperimentResult(
                    request_id=body.request_id,
                    value=value,
                    content=json.dumps(value, ensure_ascii=False),
                    raw_response={
                        "message": {"content": json.dumps(value, ensure_ascii=False)}
                    },
                )
            return response

    async def scenario() -> dict[str, Any]:
        manager = InterviewSessions()
        config = body().model_copy(update={"profile_id": profile().profile_id})
        session = manager.create(profile(), config, TwoTurnModel())
        first = await settled(manager, session.interview_id)
        assert first.current_question
        manager.submit(
            session.interview_id,
            AnswerSubmit(
                submission_id="first",
                question_id=first.current_question.question_id,
                text="첫 답변: 비용 비교",
                input_mode="manual",
            ),
        )
        second = await settled(manager, session.interview_id)
        assert second.status == "ready" and second.current_question
        manager.submit(
            session.interview_id,
            AnswerSubmit(
                submission_id="second",
                question_id=second.current_question.question_id,
                text="나중 답변: 비용의 표본",
                input_mode="manual",
            ),
        )
        await settled(manager, session.interview_id)
        exported = manager.export(session.interview_id)
        await manager.close()
        return exported

    study = build(asyncio.run(scenario()))
    assert len(study.items) == 16
    artifacts = {a.artifact_id: a.text for a in study.artifacts}
    second_question = next(
        i for i in study.items if i.item_id == "question:q2:relevant"
    )
    first_decision = next(
        i for i in study.items if i.item_id == "decision:first:observation_supported"
    )
    for item in [second_question, first_decision]:
        context = "\n".join(artifacts[source] for source in item.source_ids)
        assert "첫 답변: 비용 비교" in context
        assert "나중 답변: 비용의 표본" not in context


@pytest.mark.parametrize(
    "mutation",
    ["future_transcript", "practice", "system_style", "content", "raw_content"],
)
def test_captured_context_and_response_text_cannot_disagree_with_review_source(
    mutation: str,
) -> None:
    data = runtime_export()
    build(data)
    if mutation in {"future_transcript", "practice"}:
        message = data["model_calls"][0]["request"]["request"]["messages"][-1]
        payload = json.loads(message["content"])
        if mutation == "future_transcript":
            payload["context"]["transcript"] = [{"answer": "future response"}]
        else:
            payload["context"]["practice_only"]["competencies"] = []
        message["content"] = json.dumps(payload)
    elif mutation == "system_style":
        data["configuration"]["config"]["system_prompt"] = "different style"
    elif mutation == "content":
        data["model_calls"][-1]["response"]["content"] = "{}"
    else:
        data["model_calls"][-1]["response"]["raw_response"]["message"]["content"] = "{}"
    with pytest.raises(ValueError):
        build(data)


def test_shared_reader_accepts_empty_interruption_only_when_explicit() -> None:
    from server.evaluation.runtime_review import read_runtime_export

    async def scenario() -> dict[str, Any]:
        manager = InterviewSessions()
        config = body().model_copy(update={"profile_id": profile().profile_id})
        created = manager.create(profile(), config, Model())
        manager.interrupt(created.interview_id)
        await manager.close()
        return manager.export(created.interview_id)

    raw = json.dumps(asyncio.run(scenario()))
    assert read_runtime_export(raw, allow_empty=True).snapshot.questions == []
    with pytest.raises(ValueError):
        read_runtime_export(raw)


def _legacy_practice_context(data: dict[str, Any]) -> dict[str, Any]:
    legacy = deepcopy(data)
    fields = {"persona_role", "objective", "competencies", "sample_questions"}
    for call in legacy["model_calls"]:
        message = call["request"]["request"]["messages"][-1]
        payload = json.loads(message["content"])
        payload["context"]["practice_only"] = {
            key: value
            for key, value in payload["context"]["practice_only"].items()
            if key in fields
        }
        message["content"] = json.dumps(payload, ensure_ascii=False)
    return legacy


@pytest.mark.parametrize("legacy", [False, True])
def test_exact_legacy_and_current_persona_projections_remain_reviewable(
    legacy: bool,
) -> None:
    data = runtime_export()
    if legacy:
        data = _legacy_practice_context(data)
    else:
        payload = json.loads(
            data["model_calls"][0]["request"]["request"]["messages"][-1]["content"]
        )
        policy = payload["context"]["practice_only"]
        assert policy["fictional"] is True
        assert policy["tone"] == data["profile"]["persona"]["tone"]
        assert len(policy["question_quality_review"]) == 6
    original = deepcopy(data)
    assert len(build(data).items) == 8
    assert data == original


@pytest.mark.parametrize(
    "field,value",
    [
        ("fictional", False),
        ("tone", ["unrecorded persona tone"]),
        ("questioning_style", ["unrecorded question style"]),
        ("competency_priority", ["absent competency"]),
        ("reactions", {}),
        ("clarification_style", "unrecorded clarification style"),
        ("question_quality_review", {}),
        ("review_status", "semantically validated"),
        ("extra_policy", "unrecorded policy"),
    ],
)
def test_current_persona_policy_tampering_is_rejected(field: str, value: Any) -> None:
    data = runtime_export()
    message = data["model_calls"][0]["request"]["request"]["messages"][-1]
    payload = json.loads(message["content"])
    payload["context"]["practice_only"][field] = value
    message["content"] = json.dumps(payload, ensure_ascii=False)
    with pytest.raises(ValueError):
        build(data)


@pytest.mark.parametrize("legacy", [False, True])
def test_persona_context_cannot_be_partially_downgraded_or_rewritten(
    legacy: bool,
) -> None:
    data = runtime_export()
    if legacy:
        data = _legacy_practice_context(data)
    message = data["model_calls"][-1]["request"]["request"]["messages"][-1]
    payload = json.loads(message["content"])
    if legacy:
        payload["context"]["practice_only"]["persona_role"] = "different role"
    else:
        del payload["context"]["practice_only"]["tone"]
    message["content"] = json.dumps(payload, ensure_ascii=False)
    with pytest.raises(ValueError):
        build(data)
