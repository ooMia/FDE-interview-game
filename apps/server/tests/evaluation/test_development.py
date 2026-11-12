"""Conditional development criteria never rewrite actual rater provenance."""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from test_collection import study, submission

from server.evaluation.collection import collect
from server.evaluation.development import evaluate_development, freeze_baseline
from server.evaluation.engine import evaluate
from server.evaluation.models import Dataset

pytestmark = pytest.mark.unit


def bundle(labels: list[str] | None = None) -> dict[str, Any]:
    data = study()
    return collect(
        data,
        submission(data, "a", ["yes", "no", "abstain"], "human"),
        submission(data, "b", labels or ["yes", "no", "no"], "synthetic"),
    )


def dataset() -> Dataset:
    path = (
        Path(__file__).parents[2] / "src/server/evaluation/fixtures/synthetic-v1.json"
    )
    return Dataset.model_validate_json(path.read_text())


def frozen(data: dict[str, Any] | None = None) -> dict[str, Any]:
    return freeze_baseline(data or bundle(), "test-baseline-v1", assume_b_human=True)


def run_check(
    baseline: dict[str, Any],
    current: dict[str, Any] | None = None,
    model_data: Dataset | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    return evaluate_development(
        baseline,
        current or bundle(),
        model_data or dataset(),
        baseline_hash=baseline["baseline_hash"],
        assume_b_human=True,
        **kwargs,
    )


def test_current_data_establishes_conditional_g0_and_unblocks_development_g1():
    original = bundle()
    before = copy.deepcopy(original)
    baseline = frozen(original)
    report = run_check(baseline, original)
    assert report["contract_version"] == "0.2.0"
    assert report["gates"]["G0"]["status"] == "PASS"
    assert report["gates"]["G1"]["status"] == "PASS"
    assert report["permission"]["model_connection"] is True
    assert report["permission"]["web_implementation"] is True
    assert report["permission"]["human_validated_claim"] is False
    assert report["assumptions"]["B_treated_as_human_for_statistics"] is True
    assert report["actual_origins"] == {"A": "human", "B": "synthetic"}
    assert report["baseline_relation"] == "establishment_on_reference_data"
    assert report["statistics"]["pair_coverage"] == pytest.approx(2 / 3)
    assert report["statistics"]["judge_accuracy"] is None
    assert original == before
    assert evaluate(dataset()).gates["G0"].status == "INCONCLUSIVE"


def test_assumption_must_be_explicit():
    with pytest.raises(ValueError, match="assum"):
        freeze_baseline(bundle(), "v1", assume_b_human=False)
    baseline = frozen()
    with pytest.raises(ValueError, match="assum"):
        evaluate_development(
            baseline,
            bundle(),
            dataset(),
            baseline_hash=baseline["baseline_hash"],
            assume_b_human=False,
        )


def test_degradation_fails_without_rewriting_frozen_floors():
    baseline = frozen()
    before = copy.deepcopy(baseline)
    result = run_check(baseline, bundle(["no", "yes", "no"]))
    assert result["gates"]["G0"]["status"] == "FAIL"
    assert "raw_agreement" in result["gates"]["G0"]["failed_assertions"]
    assert result["permission"]["model_connection"] is False
    assert baseline == before


def test_unanswered_or_more_abstentions_cannot_inflate_agreement():
    baseline = frozen()
    result = run_check(baseline, bundle(["yes", "abstain", "no"]))
    assert result["gates"]["G0"]["status"] == "FAIL"
    assert "pair_coverage" in result["gates"]["G0"]["failed_assertions"]


def test_changed_sources_require_another_baseline():
    baseline = frozen()
    data = study().model_copy(update={"rubric_version": "another-rubric"})
    other = collect(
        data,
        submission(data, "a", ["yes", "no", "abstain"]),
        submission(data, "b", ["yes", "no", "no"], "synthetic"),
    )
    with pytest.raises(ValueError, match="snapshot"):
        run_check(baseline, other)


@pytest.mark.parametrize("mutation", ["floor", "reference", "hash"])
def test_baseline_tampering_is_rejected(mutation: str) -> None:
    baseline = frozen()
    original_hash = baseline["baseline_hash"]
    if mutation == "floor":
        baseline["floors"]["raw_agreement"] = 0
    elif mutation == "reference":
        baseline["reference_collection"]["calibration"][0]["gold"] = False
    else:
        baseline["baseline_hash"] = "0" * 64
    with pytest.raises(ValueError):
        evaluate_development(
            baseline,
            bundle(),
            dataset(),
            baseline_hash=original_hash,
            assume_b_human=True,
        )


def test_empty_or_degenerate_reference_is_not_a_baseline():
    data = study()
    empty = collect(
        data,
        submission(data, "a", ["abstain"] * 3),
        submission(data, "b", ["abstain"] * 3, "synthetic"),
    )
    with pytest.raises(ValueError):
        frozen(empty)


def test_known_bad_failure_still_blocks_resume():
    content = dataset().model_dump(mode="json")
    content["cases"] = [c for c in content["cases"] if c["known_bad_id"] is None]
    ids = {c["case_id"] for c in content["cases"]}
    content["trials"] = [t for t in content["trials"] if t["case_id"] in ids]
    content["pairs"] = [
        p for p in content["pairs"] if p["left"] in ids and p["right"] in ids
    ]
    data = Dataset.model_validate(content)
    result = run_check(frozen(), model_data=data)
    assert result["gates"]["G0"]["status"] != "PASS"
    assert result["permission"]["model_connection"] is False


def test_cli_produces_report_and_never_overwrites(tmp_path: Path) -> None:
    collection = tmp_path / "collection.json"
    baseline = tmp_path / "baseline.json"
    data = tmp_path / "dataset.json"
    output = tmp_path / "report.json"
    collection.write_text(json.dumps(bundle(), ensure_ascii=False))
    data.write_text(dataset().model_dump_json())
    env = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}
    prefix = [sys.executable, "-B", "-m", "server.evaluation.development"]
    freeze = subprocess.run(
        prefix
        + [
            "freeze",
            str(collection),
            "--version",
            "test-v1",
            "--assume-b-human",
            "--output",
            str(baseline),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert freeze.returncode == 0, freeze.stderr
    digest = json.loads(baseline.read_text())["baseline_hash"]
    args = [
        "evaluate",
        str(baseline),
        str(collection),
        str(data),
        "--baseline-sha256",
        digest,
        "--assume-b-human",
        "--gate",
        "G1",
        "--output",
        str(output),
    ]
    first = subprocess.run(prefix + args, capture_output=True, text=True, env=env)
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout)["gates"]["G1"]["status"] == "PASS"
    saved = output.read_bytes()
    repeated = subprocess.run(prefix + args, capture_output=True, text=True, env=env)
    assert repeated.returncode == 3
    assert output.read_bytes() == saved
    assert "Traceback" not in repeated.stderr


def test_actual_a_origin_is_not_assumed_or_rewritten():
    data = study()
    simulated_a = collect(
        data,
        submission(data, "a", ["yes", "no", "abstain"], "synthetic"),
        submission(data, "b", ["yes", "no", "no"], "synthetic"),
    )
    with pytest.raises(ValueError, match="origin"):
        frozen(simulated_a)


def test_changed_origins_cannot_reuse_baseline():
    data = study()
    changed = collect(
        data,
        submission(data, "a", ["yes", "no", "abstain"]),
        submission(data, "b", ["yes", "no", "no"], "human"),
    )
    with pytest.raises(ValueError, match="origin"):
        run_check(frozen(), changed)


def test_added_judge_labels_do_not_reset_the_rater_baseline():
    data = study()
    current = collect(
        data,
        submission(data, "a", ["yes", "no", "abstain"]),
        submission(data, "b", ["yes", "no", "no"], "synthetic"),
        judge_text=submission(data, "judge", ["yes", "no", "no"], "model"),
    )
    result = run_check(frozen(), current)
    assert result["gates"]["G0"]["status"] == "PASS"
    assert result["statistics"]["judge_accuracy"] == 1


def critical_judge_bundle():
    data = study()
    data = data.model_copy(
        update={
            "items": [item.model_copy(update={"critical": True}) for item in data.items]
        }
    )
    return collect(
        data,
        submission(data, "a", ["yes", "yes", "no"]),
        submission(data, "b", ["yes", "yes", "no"], "synthetic"),
        judge_text=submission(data, "judge", ["yes", "", ""], "model"),
    )


def test_partial_judge_critical_recall_preserves_eligible_missing_items():
    stats = frozen(critical_judge_bundle())["statistics"]
    measurement = stats["measurements"]["judge_critical_recall"]
    assert stats["judge_critical_recall"] == 0.5
    assert measurement["denominator"] == 2
    assert measurement["eligible_count"] == 2
    assert measurement["missing_count"] == 1


def test_symmetric_agreement_does_not_invent_independent_trials():
    stats = frozen(critical_judge_bundle())["statistics"]
    for name in ["positive_agreement", "negative_agreement"]:
        metric = stats["measurements"][name]
        assert metric["value"] == 1
        assert metric["eligible_count"] == 3
        assert metric["ci95"] is None
    assert (
        stats["agreement_interval_method"] == "omitted_for_symmetric_paired_agreement"
    )
