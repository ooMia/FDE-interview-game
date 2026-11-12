"""Gate boundary and complete known-bad/counterfactual regression suite."""

import copy
import hashlib
import json
from pathlib import Path

import pytest

from server.evaluation.engine import evaluate
from server.evaluation.gates import Checks, _confirmatory, _pilot, analysis_hash
from server.evaluation.models import Dataset, Gate, Metric

pytestmark = pytest.mark.unit
FIXTURE = Path(__file__).parents[2] / "src/server/evaluation/fixtures/synthetic-v1.json"


def suite() -> Dataset:
    return Dataset.model_validate_json(FIXTURE.read_text())


def test_ten_known_bad_fail_all_three_times_with_failure_identity() -> None:
    report = evaluate(suite())
    assert report.diagnostics["known_bad_coverage"].value == 1
    assert report.diagnostics["known_bad_recall"].value == 1
    assert report.metrics["M13"].value == 1
    assert report.metrics["M14"].value == 1
    assert report.gates["G0"].status == "INCONCLUSIVE"
    for number in range(1, 11):
        assert len([r for r in report.trials if r.case_id == f"KB-{number:02}"]) == 3
        assert any(
            x.startswith(f"KB-{number:02}:1:") for x in report.failure_identities
        )


def test_known_bad_can_detect_an_evaluator_that_stops_rejecting_critical_claim() -> (
    None
):
    data = suite().model_dump(mode="json")
    for trial in data["trials"]:
        if trial["case_id"] == "KB-01":
            trial["raw_output"]["claims"][0]["support"] = "supported"
    report = evaluate(Dataset.model_validate(data))
    assert report.diagnostics["known_bad_recall"].value == 0.9
    assert report.gates["G0"].status == "FAIL"


@pytest.mark.parametrize(
    "value,status", [(0.8499, "FAIL"), (0.85, "PASS"), (None, "INCONCLUSIVE")]
)
def test_gate_inclusive_boundary_and_undefined(
    value: float | None, status: str
) -> None:
    checks = Checks()
    checks.metric(
        "BA",
        Metric(value=value, numerator=None, denominator=10, eligible_count=10),
        "ge",
        0.85,
    )
    assert checks.finish().status == status


def test_known_failure_dominates_missing_evidence() -> None:
    checks = Checks()
    checks.evidence("missing", False)
    checks.metric(
        "bad", Metric(value=0, numerator=0, denominator=1, eligible_count=1), "eq", 1
    )
    assert checks.finish().status == "FAIL"


def test_held_out_human_annotations_are_required_for_oracle() -> None:
    data = suite().model_dump(mode="json")
    data["provenance"] = (
        "human_adjudicated"  # Simulated declared provenance; not a real human study.
    )
    data["human_protocol"] = dict(
        annotators=["test-a", "test-b"],
        adjudicator="test-c",
        guideline_artifact_id="gold",
        annotation_artifact_id="judge",
        held_out=True,
        independent=True,
    )
    data["calibration"] = [
        dict(
            item_id=f"j{i}",
            rater_a=bool(i % 2),
            rater_b=bool(i % 2),
            gold=bool(i % 2),
            judge=bool(i % 2),
            critical=True,
            purpose="general",
            status="agreed",
        )
        for i in range(10)
    ]
    report = evaluate(Dataset.model_validate(data))
    assert report.gates["G0"].status == "PASS"
    assert report.gates["G1"].status == "PASS"
    data["human_protocol"]["held_out"] = False
    assert evaluate(Dataset.model_validate(data)).gates["G0"].status == "INCONCLUSIVE"


def test_g2_boundary_mass_exactly_eighty_percent_requires_redesign() -> None:
    base = Metric(value=1, numerator=1, denominator=1, eligible_count=1)
    diag = {
        name: base
        for name in [
            "participant_completeness",
            "positive_fraction",
            "reflection_accuracy",
            "reflection_judge_coverage",
        ]
    }
    diag["critical_unsupported"] = base.model_copy(update={"value": 0.0})
    diag["critical_decision_errors"] = base.model_copy(update={"value": 0.0})
    diag["outcome_source_errors"] = base.model_copy(update={"value": 0.0})
    diag["boundary_mass"] = base.model_copy(update={"value": 0.8})
    gate, progression = _pilot({"M18": base}, diag, Gate(status="PASS"))
    assert gate.status == "FAIL" and progression == "REDESIGN"
    diag["boundary_mass"] = base.model_copy(update={"value": 0.79})
    assert _pilot({"M18": base}, diag, Gate(status="PASS"))[1] == "PROCEED"
    diag["critical_unsupported"] = base
    assert _pilot({"M18": base}, diag, Gate(status="PASS"))[1] == "STOP"


def test_g3_rejects_late_registration_wrong_hash_and_insufficient_sample() -> None:
    data = suite().model_dump(mode="json")
    data["outcome_plan"] = dict(
        floor=0,
        ceiling=8,
        planned_n=2,
        minimum_effect=1.0,
        preregistered_at="2026-11-01T00:00:00+09:00",
        first_outcome_at="2026-11-02T00:00:00+09:00",
        analysis_dataset_hash=analysis_hash(suite()),
        method="paired-bootstrap-percentile-v1",
        endpoint="VRU_difference_in_differences",
    )
    registration = {
        key: data["outcome_plan"][key]
        for key in [
            "floor",
            "ceiling",
            "planned_n",
            "minimum_effect",
            "method",
            "endpoint",
        ]
    }
    registration["registered_at"] = data["outcome_plan"]["preregistered_at"]
    registration_text = json.dumps(registration)
    data["artifacts"].append(
        dict(
            artifact_id="registration",
            kind="preregistration",
            text=registration_text,
            sha256=hashlib.sha256(registration_text.encode()).hexdigest(),
        )
    )
    data["outcome_plan"]["registration_artifact_id"] = "registration"
    metric = Metric(value=2, numerator=4, denominator=2, eligible_count=2, ci95=(2, 2))
    validated = Dataset.model_validate(data)
    assert (
        _confirmatory(validated, {"M18": metric}, Gate(status="PASS")).status == "PASS"
    )
    for field, value, failed in [
        (
            "preregistered_at",
            "2026-11-03T00:00:00+09:00",
            "preregistration.before_outcomes",
        ),
        ("analysis_dataset_hash", "wrong", "analysis.dataset_hash"),
        ("minimum_effect", 0.0, "preregistration.plan_binding"),
        ("planned_n", 3, "preregistration.plan_binding"),
    ]:
        changed = copy.deepcopy(data)
        changed["outcome_plan"][field] = value
        assert (
            failed
            in _confirmatory(
                Dataset.model_validate(changed), {"M18": metric}, Gate(status="PASS")
            ).failed_assertions
        )
    metric.eligible_count = 1
    assert (
        _confirmatory(validated, {"M18": metric}, Gate(status="PASS")).status
        == "INCONCLUSIVE"
    )
    metric.eligible_count = 2
    metric.ci95 = (1, 3)
    assert (
        _confirmatory(validated, {"M18": metric}, Gate(status="PASS")).status == "FAIL"
    )


def test_oracle_requires_executed_deterministic_checks() -> None:
    from server.evaluation.gates import _oracle

    data = suite()
    report = evaluate(data)
    diagnostics = report.diagnostics.copy()
    diagnostics["deterministic_checks"] = Metric(
        value=0, numerator=0, denominator=1, eligible_count=1
    )
    assert "deterministic_checks" in _oracle(data, diagnostics).failed_assertions


def test_analysis_hash_includes_zero_unit_outcome_artifacts() -> None:
    import hashlib

    from test_engine import outcome_dataset

    data = outcome_dataset()
    before = analysis_hash(Dataset.model_validate(data))
    artifact = next(a for a in data["artifacts"] if a["artifact_id"] == "p1-fixed_pre")
    artifact["text"] = "entirely changed raw outcome"
    artifact["sha256"] = hashlib.sha256(artifact["text"].encode()).hexdigest()
    assert analysis_hash(Dataset.model_validate(data)) != before


def test_g3_needs_registered_plan_artifact_bound_to_analysis_plan() -> None:
    data = suite().model_dump(mode="json")
    data["outcome_plan"] = dict(
        floor=0,
        ceiling=8,
        planned_n=2,
        minimum_effect=1.0,
        preregistered_at="2026-11-01T00:00:00+09:00",
        first_outcome_at="2026-11-02T00:00:00+09:00",
        analysis_dataset_hash=analysis_hash(suite()),
        method="paired-bootstrap-percentile-v1",
        endpoint="VRU_difference_in_differences",
    )
    metric = Metric(value=2, numerator=4, denominator=2, eligible_count=2, ci95=(2, 2))
    result = _confirmatory(
        Dataset.model_validate(data), {"M18": metric}, Gate(status="PASS")
    )
    assert result.status == "INCONCLUSIVE"
    assert "preregistration.artifact" in result.missing_assertions


def test_missing_repeats_leave_reliability_inconclusive() -> None:
    data = suite().model_dump(mode="json")
    data["trials"] = [
        t
        for t in data["trials"]
        if not (t["case_id"] == "ask" and t["trial_index"] == 3)
    ]
    report = evaluate(Dataset.model_validate(data))
    assert report.gates["reliability"].status == "INCONCLUSIVE"
    assert (
        report.gates["grounding"].status == "FAIL"
    )  # M01 explicitly penalizes missing outputs.
