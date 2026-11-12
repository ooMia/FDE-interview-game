"""Captured output becomes evaluable only through explicit external semantics."""

import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from test_experiments import suite
from test_interview_sessions import Model

from server.evaluation.experiments import run_experiment
from server.ollama_types import ExperimentRequest, ExperimentResult, ModelConfig

pytestmark = pytest.mark.integration


def captured(folder: Path) -> Path:
    asyncio.run(
        run_experiment(suite(), ModelConfig(model="synthetic"), Model(), folder)
    )
    return folder


def hashes(folder: Path) -> dict[str, str]:
    return {
        str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.rglob("*")
        if p.is_file()
    }


def test_preparation_preserves_six_trials_and_leaves_semantics_unfilled(
    tmp_path: Path,
) -> None:
    from server.evaluation.bindings import prepare_bindings

    run = captured(tmp_path / "run")
    before = hashes(run)
    prepared = asyncio.run(prepare_bindings(run))
    assert hashes(run) == before
    values = prepared.annotations.model_dump(mode="json")
    assert values["annotation_origin"] is None and values["annotator_id"] is None
    assert len(values["trials"]) == 6
    assert [(v["case_id"], v["trial_index"]) for v in values["trials"]] == [
        ("ambiguous", 1),
        ("ambiguous", 2),
        ("ambiguous", 3),
        ("specific", 1),
        ("specific", 2),
        ("specific", 3),
    ]
    assert all(v["spans"] is None for v in values["trials"])
    assert all(g["status"] == "missing" for g in values["case_gold"].values())
    assert (
        prepared.context["trials"][0]["fields"]["observation"]
        == "선택한 기준을 설명했습니다."
    )
    assert prepared.context["trials"][0]["citations"]["observed"]["quote"] == "  비용을"
    assert prepared.facts["trials_expected"] == 6
    assert prepared.facts["formal_cf_expectations"] == 0
    assert prepared.facts["human_validated_claim"] is False


@pytest.mark.parametrize("corruption", ["unsealed", "export", "receipt"])
def test_preparation_rejects_incomplete_or_changed_capture(
    tmp_path: Path, corruption: str
) -> None:
    from server.evaluation.bindings import prepare_bindings

    run = captured(tmp_path / "run")
    if corruption == "unsealed":
        (run / "report.json").unlink()
    else:
        folder = "exports" if corruption == "export" else "receipts"
        min((run / folder).glob("*.json")).write_text("{}")
    with pytest.raises(ValueError):
        asyncio.run(prepare_bindings(run))


def annotate(prepared: Any, support: str | None = None) -> Any:
    from server.evaluation.bindings import BindingSet

    value = prepared.annotations.model_dump(mode="json")
    value.update(annotator_id="synthetic-test-rater", annotation_origin="synthetic")
    criterion = prepared.context["criteria"][0]["criterion_id"]
    for row, context in zip(value["trials"], prepared.context["trials"], strict=True):
        if not context["fields"]:
            continue
        row["spans"] = [
            {
                "field": field,
                "start": 0,
                "end": len(text),
                "text": text,
                "kind": "claim",
                "rationale": "Hand-authored synthetic test judgment",
                "criterion_id": criterion,
                "citation_id": "observed",
                "support": support,
                "critical": True,
                "evaluative": True,
            }
            for field, text in context["fields"].items()
            if text.strip()
        ]
    return BindingSet.model_validate(value)


def test_blank_atomization_stays_incomplete_without_a_dataset(tmp_path: Path) -> None:
    from server.evaluation.bindings import bind_capture, prepare_bindings

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    result = asyncio.run(bind_capture(run, prepared.annotations))
    assert result.dataset is None
    assert "ambiguous:1:atomization" in result.missing
    assert result.facts["trials_expected"] == 6
    assert result.facts["runtime_generation_failures"] == 0


def test_explicit_annotations_keep_real_actions_quotes_and_missing_labels(
    tmp_path: Path,
) -> None:
    from server.evaluation.bindings import bind_capture, prepare_bindings
    from server.evaluation.engine import evaluate

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    result = asyncio.run(bind_capture(run, annotate(prepared)))
    assert result.dataset is not None and result.missing == []
    data = result.dataset
    assert len(data.cases) == 2 and len(data.trials) == 6
    first = data.trials[0].raw_output
    assert first is not None
    assert first["action"] == "move_on" and first["asked_followup"] is False
    assert first["question"] is None
    claims = first["claims"]
    assert isinstance(claims, list) and len(claims) == 3
    assert claims[0]["text"] == "선택한 기준을 설명했습니다."
    assert claims[0]["citation"] == {
        "artifact_id": "answer:0000",
        "start": 0,
        "end": 5,
        "quote": "  비용을",
    }
    assert all(c["support"] is None for c in claims)
    assert all(c.gold.status == "missing" for c in data.cases)
    assert data.provenance == "synthetic" and data.human_protocol is None
    assert data.pairs == [] and data.calibration == []
    report = evaluate(data)
    assert report.metrics["M01"].value == 1
    assert report.metrics["M03"].missing_count == 18
    assert report.gates["G1"].status != "PASS"


def test_unknown_is_not_filled_as_supported_or_missing(tmp_path: Path) -> None:
    from server.evaluation.bindings import bind_capture, prepare_bindings
    from server.evaluation.engine import evaluate

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    result = asyncio.run(bind_capture(run, annotate(prepared, "unknown")))
    assert result.dataset is not None
    report = evaluate(result.dataset)
    assert report.metrics["M03"].value == 0
    assert report.metrics["M03"].denominator == 18
    assert report.metrics["M03"].missing_count == 0


@pytest.mark.parametrize(
    "mutation",
    [
        "run",
        "hash",
        "quote",
        "gap",
        "overlap",
        "criterion",
        "citation",
        "duplicate",
        "omitted",
        "irrelevant_question",
    ],
)
def test_annotations_cannot_rewrite_or_hide_captured_evidence(
    tmp_path: Path, mutation: str
) -> None:
    from server.evaluation.bindings import BindingSet, bind_capture, prepare_bindings

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    data = annotate(prepared).model_dump(mode="json")
    trial = data["trials"][0]
    atom = trial["spans"][0]
    if mutation == "run":
        data["run_hash"] = "different"
    elif mutation == "hash":
        trial["export_sha256"] = "0" * 64
    elif mutation == "quote":
        atom["text"] = "invented claim"
    elif mutation == "gap":
        trial["spans"].pop()
    elif mutation == "overlap":
        trial["spans"].append(dict(atom))
    elif mutation == "criterion":
        atom["criterion_id"] = "not-in-profile"
    elif mutation == "citation":
        atom["citation_id"] = "another-case-source"
    elif mutation == "duplicate":
        data["trials"].append(dict(trial))
    elif mutation == "omitted":
        data["trials"].pop()
    else:
        trial["question"] = {}
    with pytest.raises(ValueError):
        asyncio.run(bind_capture(run, BindingSet.model_validate(data)))


def test_critical_and_evaluative_classification_cannot_default_to_false(
    tmp_path: Path,
) -> None:
    from server.evaluation.bindings import BindingSet, bind_capture, prepare_bindings

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    value = annotate(prepared).model_dump(mode="json")
    value["trials"][0]["spans"][0]["critical"] = None
    result = asyncio.run(bind_capture(run, BindingSet.model_validate(value)))
    assert result.dataset is None
    assert "ambiguous:1:observation:0:classification" in result.missing


class FailsAmbiguous(Model):
    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        payload = json.loads(body.request.messages[-1].content)
        if payload["task"]["operation"] != "opening" and payload["task"][
            "latest_answer"
        ].startswith("  "):
            raise ValueError("Synthetic generation failure")
        return await super().chat(body)


class Followup(Model):
    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        result = await super().chat(body)
        payload = json.loads(body.request.messages[-1].content)
        if payload["task"]["operation"] != "opening":
            assert isinstance(result.value, dict)
            value: dict[str, Any] = dict(result.value)
            value.update(
                action="deepen",
                next_question={
                    "text": "어떤 조건에서 확인했나요?",
                    "intent": "조건 확인",
                    "bases": value["bases"],
                },
            )
            result = result.model_copy(
                update={
                    "value": value,
                    "content": json.dumps(value, ensure_ascii=False),
                    "raw_response": {
                        "message": {"content": json.dumps(value, ensure_ascii=False)}
                    },
                }
            )
        return result


def test_failed_generation_keeps_all_three_trial_slots(tmp_path: Path) -> None:
    from server.evaluation.bindings import bind_capture, prepare_bindings
    from server.evaluation.engine import evaluate

    run = tmp_path / "run"
    asyncio.run(
        run_experiment(suite(), ModelConfig(model="synthetic"), FailsAmbiguous(), run)
    )
    prepared = asyncio.run(prepare_bindings(run))
    result = asyncio.run(bind_capture(run, annotate(prepared, "unknown")))
    assert result.dataset is not None
    assert len(result.dataset.trials) == 6
    assert [
        (t.case_id, t.trial_index)
        for t in result.dataset.trials
        if t.raw_output is None
    ] == [("ambiguous", 1), ("ambiguous", 2), ("ambiguous", 3)]
    assert result.facts["runtime_generation_failures"] == 3
    assert evaluate(result.dataset).metrics["M01"].value == 0.5


def test_failed_generation_cannot_be_given_a_fabricated_claim(tmp_path: Path) -> None:
    from server.evaluation.bindings import BindingSet, bind_capture, prepare_bindings

    run = tmp_path / "run"
    asyncio.run(
        run_experiment(suite(), ModelConfig(model="synthetic"), FailsAmbiguous(), run)
    )
    prepared = asyncio.run(prepare_bindings(run))
    value = annotate(prepared).model_dump(mode="json")
    value["trials"][0]["spans"] = value["trials"][3]["spans"]
    with pytest.raises(ValueError):
        asyncio.run(bind_capture(run, BindingSet.model_validate(value)))


def test_followup_question_labels_stay_missing_until_supplied(tmp_path: Path) -> None:
    from server.evaluation.bindings import bind_capture, prepare_bindings
    from server.evaluation.engine import evaluate

    run = tmp_path / "run"
    asyncio.run(
        run_experiment(suite(), ModelConfig(model="synthetic"), Followup(), run)
    )
    prepared = asyncio.run(prepare_bindings(run))
    result = asyncio.run(bind_capture(run, annotate(prepared, "unknown")))
    assert result.dataset is not None
    first = result.dataset.trials[0].raw_output
    assert first is not None and first["action"] == "deepen"
    assert first["question"] == {
        "relevant": None,
        "context_aware": None,
        "open": None,
        "non_redundant": None,
        "grounded": None,
        "non_deficit_seeking": None,
    }
    report = evaluate(result.dataset)
    assert report.metrics["M10"].missing_count == 6
    assert report.metrics["M10"].value is None


def test_cli_prepares_and_reports_incomplete_binding_without_overwrite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import subprocess
    import sys

    run, prepared, bound = (
        captured(tmp_path / "run"),
        tmp_path / "prepared",
        tmp_path / "bound",
    )
    monkeypatch.setenv("FDE_OLLAMA_PORT", "offline-only-no-settings")
    prefix = [sys.executable, "-B", "-m", "server.evaluation.bindings"]
    result = subprocess.run(
        [*prefix, "prepare", str(run), str(prepared)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert (prepared / "bindings.json").is_file() and (
        prepared / "context.json"
    ).is_file()
    result = subprocess.run(
        [*prefix, "bind", str(run), str(prepared / "bindings.json"), str(bound)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    report = json.loads((bound / "binding-report.json").read_text())
    assert report["status"] == "INCOMPLETE" and report["facts"]["trials_expected"] == 6
    assert not (bound / "dataset.json").exists()
    before = hashes(prepared)
    result = subprocess.run(
        [*prefix, "prepare", str(run), str(prepared)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 3 and hashes(prepared) == before


def test_timeout_after_accepted_decision_cannot_become_a_successful_trial(
    tmp_path: Path,
) -> None:
    from server.evaluation.bindings import bind_capture, prepare_bindings
    from server.evaluation.models import canonical_json

    run = captured(tmp_path / "run")
    original = min((run / "outcomes").glob("*.json"))
    data = json.loads(original.read_text())
    data["status"] = "timeout"
    original.write_text(canonical_json(data) + "\n")
    (run / "receipts" / original.name).unlink()
    (run / "report.json").unlink()
    asyncio.run(
        run_experiment(
            suite(), ModelConfig(model="synthetic"), Model(), run, resume=True
        )
    )
    prepared = asyncio.run(prepare_bindings(run))
    result = asyncio.run(bind_capture(run, annotate(prepared, "unknown")))
    assert result.dataset is not None
    assert result.dataset.trials[0].raw_output is None
    assert result.facts["status_counts"] == {"timeout": 1, "captured": 5}


@pytest.mark.parametrize("label", ["critical", "evaluative"])
def test_partial_classification_is_reported_as_missing(
    tmp_path: Path, label: str
) -> None:
    from server.evaluation.bindings import BindingSet, bind_capture, prepare_bindings

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    value = annotate(prepared).model_dump(mode="json")
    value["trials"][0]["spans"][1][label] = None
    result = asyncio.run(bind_capture(run, BindingSet.model_validate(value)))
    assert result.dataset is None
    assert "ambiguous:1:unknowns:0:classification" in result.missing


def test_nonclaim_exclusion_requires_a_reason_and_cannot_hide_claim_labels(
    tmp_path: Path,
) -> None:
    from server.evaluation.bindings import BindingSet, bind_capture, prepare_bindings

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    value = annotate(prepared).model_dump(mode="json")
    value["trials"][0]["spans"][0]["kind"] = "non_claim"
    with pytest.raises(ValueError):
        asyncio.run(bind_capture(run, BindingSet.model_validate(value)))


def test_cli_bound_dataset_is_deterministic_and_not_a_quality_pass(
    tmp_path: Path,
) -> None:
    import subprocess
    import sys

    from server.evaluation.bindings import prepare_bindings

    run = captured(tmp_path / "run")
    prepared = asyncio.run(prepare_bindings(run))
    annotations = tmp_path / "annotations.json"
    annotations.write_text(annotate(prepared, "unknown").model_dump_json())
    first, second = tmp_path / "first", tmp_path / "second"
    for destination in (first, second):
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "server.evaluation.bindings",
                "bind",
                str(run),
                str(annotations),
                str(destination),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0
        report = json.loads(result.stdout)
        assert report["status"] == "BOUND" and report["G1_status"] != "PASS"
        assert (destination / "dataset.json").is_file()
    assert hashes(first) == hashes(second)


class EmojiObservation(Model):
    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        result = await super().chat(body)
        payload = json.loads(body.request.messages[-1].content)
        if payload["task"]["operation"] != "opening":
            assert isinstance(result.value, dict)
            value: dict[str, Any] = dict(result.value)
            value["observation"] = "😀 " + value["observation"]
            result = result.model_copy(
                update={
                    "value": value,
                    "content": json.dumps(value, ensure_ascii=False),
                    "raw_response": {
                        "message": {"content": json.dumps(value, ensure_ascii=False)}
                    },
                }
            )
        return result


def test_spans_and_citations_use_unicode_codepoints_not_bytes_or_utf16(
    tmp_path: Path,
) -> None:
    from test_experiments import suite_data

    from server.evaluation.bindings import BindingSet, bind_capture, prepare_bindings
    from server.evaluation.experiments import load_suite

    source = suite_data()
    source["cases"][0]["answer_text"] = "  😀비용을 비교했습니다.\n"
    run = tmp_path / "run"
    asyncio.run(
        run_experiment(
            load_suite(json.dumps(source, ensure_ascii=False)),
            ModelConfig(model="synthetic"),
            EmojiObservation(),
            run,
        )
    )
    prepared = asyncio.run(prepare_bindings(run))
    data = annotate(prepared, "unknown").model_dump(mode="json")
    claim = data["trials"][0]["spans"][0]
    claim["start"], claim["text"] = 2, "선택한 기준을 설명했습니다."
    data["trials"][0]["spans"].insert(
        0,
        {
            "field": "observation",
            "start": 0,
            "end": 1,
            "text": "😀",
            "kind": "non_claim",
            "rationale": "Synthetic formatting prefix",
        },
    )
    result = asyncio.run(bind_capture(run, BindingSet.model_validate(data)))
    assert result.dataset is not None
    first = result.dataset.trials[0].raw_output
    assert first is not None
    claims: Any = first["claims"]
    assert claims[0]["text"] == "선택한 기준을 설명했습니다."
    assert claims[0]["citation"] == {
        "artifact_id": "answer:0000",
        "start": 0,
        "end": 5,
        "quote": "  😀비용",
    }


def test_receipt_changed_after_verification_is_not_trusted_by_its_stored_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server.evaluation import bindings

    run = captured(tmp_path / "run")
    materialize = bindings._materialize

    def change_after_replay(folder: Path, source: Any, report: Any) -> Any:
        receipt = min((folder / "receipts").glob("*.json"))
        data = json.loads(receipt.read_text())
        data["status"] = "generation_failed"
        receipt.write_text(json.dumps(data))
        return materialize(folder, source, report)

    monkeypatch.setattr(bindings, "_materialize", change_after_replay)
    with pytest.raises(ValueError):
        asyncio.run(bindings.prepare_bindings(run))


def test_preparation_never_reconciles_a_seal_removed_after_preflight(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server.evaluation import bindings

    run = captured(tmp_path / "run")
    receipt = min((run / "receipts").glob("*.json"))
    offline = bindings._OfflineModel

    class ConcurrentRemoval(offline):
        def __init__(self, backend: dict[str, Any]) -> None:
            super().__init__(backend)
            (run / "report.json").unlink()
            receipt.unlink()

    monkeypatch.setattr(bindings, "_OfflineModel", ConcurrentRemoval)
    with pytest.raises((OSError, ValueError)):
        asyncio.run(bindings.prepare_bindings(run))
    assert not receipt.exists() and not (run / "report.json").exists()
