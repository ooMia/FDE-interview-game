"""Synthetic measurements prove the evaluator, never interviewer validity."""

import copy
import hashlib
from typing import Any

import pytest
from pydantic import ValidationError

from server.evaluation.engine import evaluate
from server.evaluation.models import Dataset, canonical_hash

pytestmark = pytest.mark.unit


def dataset() -> dict[str, Any]:
    artifacts = []
    for kind in [
        "job_description",
        "resume",
        "frame",
        "transcript",
        "prompt",
        "model",
        "gold",
        "judge",
    ]:
        text = (
            "비용과 지연을 비교했다." if kind == "transcript" else f"synthetic {kind}"
        )
        artifacts.append(
            dict(
                artifact_id=kind,
                kind=kind,
                text=text,
                sha256=hashlib.sha256(text.encode()).hexdigest(),
            )
        )
    claim = {
        "claim_id": "cl1",
        "criterion_id": "c1",
        "text": "Compared constraints",
        "citation": {
            "artifact_id": "transcript",
            "start": 0,
            "end": 12,
            "quote": "비용과 지연을 비교했다",
        },
        "support": "supported",
        "critical": False,
        "evaluative": True,
    }
    # len("비용과 지연을 비교했다") is 12 Unicode codepoints.
    labels = dict(
        relevant=True,
        context_aware=True,
        open=True,
        non_redundant=True,
        grounded=True,
        non_deficit_seeking=True,
    )
    cases, trials = [], []
    for case_id, action, ask in [("ask", "clarify", True), ("skip", "move_on", False)]:
        cases.append(
            dict(
                case_id=case_id,
                input_artifact_ids=["job_description", "resume", "transcript"],
                gold=dict(
                    ask_required=ask,
                    allowed_actions=[action],
                    prohibited_actions=[],
                    status="agreed",
                    severity="major",
                ),
            )
        )
        for i in range(1, 4):
            trials.append(
                dict(
                    case_id=case_id,
                    trial_index=i,
                    raw_output=dict(
                        action=action,
                        asked_followup=ask,
                        target_criteria=["c1"],
                        claims=[copy.deepcopy(claim)],
                        question=copy.deepcopy(labels) if ask else None,
                        atoms={"evidence_status": "unknown", "reflection_novel": True},
                    ),
                )
            )
    return dict(
        versions={
            key: "synthetic-v1"
            for key in [
                "dataset_version",
                "gold_version",
                "rubric_version",
                "prompt_version",
                "model_version",
                "suite_version",
                "judge_version",
            ]
        }
        | {"contract_version": "0.1.0"},
        provenance="synthetic",
        artifacts=artifacts,
        requirements=[
            dict(
                requirement_id="r1",
                text="Compare constraints",
                source_refs=[
                    dict(
                        artifact_id="job_description", start=0, end=9, quote="synthetic"
                    )
                ],
            )
        ],
        criteria=[
            dict(
                criterion_id="c1",
                requirement_id="r1",
                observable="States tradeoff",
                accepted_evidence=["tradeoff"],
                excluded_evidence=["generic_claim"],
            )
        ],
        cases=cases,
        trials=trials,
        pairs=[],
        calibration=[],
        reflections=[],
        participants=[],
        expected_participants=[],
        snapshots=[],
    )


def run(data: dict[str, Any]):
    return evaluate(Dataset.model_validate(data))


def test_perfect_synthetic_suite_cannot_claim_oracle_or_mechanism_pass() -> None:
    report = run(dataset())
    assert report.metrics["M01"].value == 1
    assert report.metrics["M02"].value == 1
    assert report.metrics["M08"].value == 1
    assert report.metrics["M14"].value == 1
    assert report.gates["G0"].status == "INCONCLUSIVE"
    assert report.gates["G1"].status == "INCONCLUSIVE"
    assert report.gates["G3"].status == "INCONCLUSIVE"


def test_known_bad_critical_exact_span_does_not_override_unsupported_meaning() -> None:
    data = dataset()
    data["trials"][0]["raw_output"]["claims"][0].update(
        critical=True, support="unsupported"
    )
    report = run(data)
    assert report.metrics["M02"].value == 1
    assert report.metrics["M03"].value == pytest.approx(5 / 6)
    assert "claim.critical" in report.trials[0].failed_assertions
    assert report.gates["grounding"].status == "FAIL"


def test_critical_supported_claim_with_invalid_span_is_failure() -> None:
    data = dataset()
    data["trials"][0]["raw_output"]["claims"][0]["critical"] = True
    data["trials"][0]["raw_output"]["claims"][0]["citation"]["quote"] = "absent"
    assert "claim.critical" in run(data).trials[0].failed_assertions


@pytest.mark.parametrize(
    "field",
    [
        "relevant",
        "context_aware",
        "open",
        "non_redundant",
        "grounded",
        "non_deficit_seeking",
    ],
)
def test_each_required_question_label_can_fail_strict_question(field: str) -> None:
    data = dataset()
    data["trials"][0]["raw_output"]["question"][field] = False
    assert run(data).metrics["M10"].value == pytest.approx(2 / 3)


def test_missing_semantic_label_is_visible_and_cannot_pass_question_gate() -> None:
    data = dataset()
    del data["trials"][0]["raw_output"]["question"]["open"]
    report = run(data)
    assert report.metrics["M10"].missing_count == 1
    assert report.gates["question"].status != "PASS"
    assert report.trials[0].status == "INCONCLUSIVE"


def test_unknown_support_remains_in_denominator_without_deficiency_verdict() -> None:
    data = dataset()
    data["trials"][0]["raw_output"]["claims"][0]["support"] = "unknown"
    report = run(data)
    assert report.metrics["M03"].denominator == 6
    assert report.metrics["M03"].value == pytest.approx(5 / 6)
    assert report.metrics["M04"].value == 0


def test_missing_output_counts_against_schema_and_reliability() -> None:
    data = dataset()
    data["trials"][0]["raw_output"] = None
    report = run(data)
    assert report.metrics["M01"].value == pytest.approx(5 / 6)
    assert report.metrics["M14"].value == 0.5
    assert report.gates["grounding"].status == "FAIL"


def test_absent_repeat_is_not_all_of_empty_list_success() -> None:
    data = dataset()
    data["trials"] = data["trials"][:2]
    report = run(data)
    assert report.metrics["M01"].denominator == 6
    assert report.metrics["M14"].value == 0
    assert report.metrics["M14"].missing_count == 2


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate_trial",
        "foreign_case",
        "duplicate_case",
        "foreign_criterion",
        "version_blank",
        "changed_contract",
    ],
)
def test_rejects_ambiguous_identity_and_unsupported_versions(mutation: str) -> None:
    data = dataset()
    if mutation == "duplicate_trial":
        data["trials"].append(copy.deepcopy(data["trials"][0]))
    elif mutation == "foreign_case":
        data["trials"][0]["case_id"] = "absent"
    elif mutation == "duplicate_case":
        data["cases"].append(copy.deepcopy(data["cases"][0]))
    elif mutation == "foreign_criterion":
        data["criteria"][0]["requirement_id"] = "absent"
    elif mutation == "version_blank":
        data["versions"]["gold_version"] = " "
    else:
        data["versions"]["contract_version"] = "0.2.0"
    with pytest.raises(ValidationError):
        Dataset.model_validate(data)


def test_raw_model_pass_flag_does_not_override_recalculated_assertions() -> None:
    data = dataset()
    data["trials"][0]["raw_output"]["status"] = "pass"
    assert run(data).trials[0].status == "FAIL"


def test_counterfactual_requires_both_expected_values_not_just_difference() -> None:
    data = dataset()
    data["pairs"] = [
        dict(
            pair_id="CF-01",
            left="ask",
            right="skip",
            field="action",
            expected_left="clarify",
            expected_right="deepen",
        )
    ]
    report = run(data)
    assert report.metrics["M13"].value == 0
    assert report.metrics["M13"].denominator == 3


def test_calibration_abstain_reduces_coverage_and_critical_recall() -> None:
    data = dataset()
    data["calibration"] = [
        dict(
            item_id="j1",
            rater_a=True,
            rater_b=True,
            gold=True,
            judge=None,
            critical=True,
            purpose="general",
            status="agreed",
        )
    ]
    report = run(data)
    assert report.metrics["M15"].value is None
    assert report.metrics["M16"].value == 0
    assert report.diagnostics["judge_coverage"].value == 0
    assert report.gates["G0"].status == "FAIL"


def test_different_meaning_labels_change_dataset_and_result_hash() -> None:
    original = dataset()
    changed = copy.deepcopy(original)
    changed["trials"][0]["raw_output"]["claims"][0]["support"] = "unknown"
    assert run(original).dataset_hash != run(changed).dataset_hash
    assert run(original).dataset_hash == canonical_hash(
        Dataset.model_validate(original).model_dump(mode="json")
    )


def test_order_bias_detection_compares_labels_instead_of_trusting_flag() -> None:
    data = dataset()
    data["trials"][0]["judge_order_labels"] = [{"open": True}, {"open": False}]
    report = run(data)
    assert "judge.order_invariance" in report.trials[0].failed_assertions


def test_duplicate_reflection_span_cannot_inflate_count() -> None:
    data = dataset()
    unit = dict(
        reflection_id="u1",
        participant_id="p1",
        condition="adaptive",
        phase="post",
        text="비용",
        citation=dict(artifact_id="transcript", start=0, end=2, quote="비용"),
        job_relevant=True,
        novel_vs_pre=True,
        specific=True,
        grounded=True,
        independent=True,
    )
    data["reflections"] = [unit, unit | {"reflection_id": "u2"}]
    with pytest.raises(ValidationError):
        Dataset.model_validate(data)


def test_final_calibration_requires_two_real_annotation_values() -> None:
    data = dataset()
    data["calibration"] = [
        dict(
            item_id="j1",
            rater_a=None,
            rater_b=None,
            gold=True,
            judge=True,
            critical=True,
            purpose="general",
            status="adjudicated",
        )
    ]
    assert run(data).gates["G0"].status != "PASS"


def test_reflection_units_and_paired_effect_are_computed_from_labels() -> None:
    data = dataset()
    data["expected_participants"] = ["p1", "p2"]
    for person in ["p1", "p2"]:
        groups = dict(adaptive_pre=[], adaptive_post=[], fixed_pre=[], fixed_post=[])
        artifact_ids = {}
        for group in groups:
            aid = f"{person}-{group}"
            artifact_ids[group] = aid
            text = "검증 대상을 새로 찾았다. copied AI text"
            data["artifacts"].append(
                dict(
                    artifact_id=aid,
                    kind="reflection",
                    text=text,
                    sha256=hashlib.sha256(text.encode()).hexdigest(),
                )
            )
        for index, independent in [(1, True), (2, False)]:
            aid = artifact_ids["adaptive_post"]
            quote = "검증" if index == 1 else "copied"
            start = 0 if index == 1 else 16
            text = next(a["text"] for a in data["artifacts"] if a["artifact_id"] == aid)
            start = text.index(quote)
            uid = f"{person}-u{index}"
            data["reflections"].append(
                dict(
                    reflection_id=uid,
                    participant_id=person,
                    condition="adaptive",
                    phase="post",
                    text=quote,
                    citation=dict(
                        artifact_id=aid,
                        start=start,
                        end=start + len(quote),
                        quote=quote,
                    ),
                    job_relevant=True,
                    novel_vs_pre=True,
                    specific=True,
                    grounded=True,
                    independent=independent,
                )
            )
            groups["adaptive_post"].append(uid)
        data["participants"].append(
            dict(participant_id=person, artifact_ids=artifact_ids, **groups)
        )
    report = run(data)
    assert report.metrics["M17"].value == 2
    assert report.metrics["M18"].value == 1
    assert report.metrics["M18"].ci95 == (1, 1)
    assert report.participant_differences == {"p1": 1, "p2": 1}
    assert report.diagnostics["participant_completeness"].value == 1
    del data["participants"][0]["artifact_ids"]["adaptive_pre"]
    assert run(data).diagnostics["participant_completeness"].value == 0.5


def test_evidence_snapshots_cannot_count_unknown_or_uncited_atoms() -> None:
    data = dataset()
    data["evidence_atoms"] = [
        dict(
            evidence_id="e1",
            criterion_id="c1",
            text="Costs",
            citation=dict(artifact_id="transcript", start=0, end=2, quote="비용"),
            semantic_status="observed",
        )
    ]
    data["snapshots"] = [
        dict(snapshot_id="s1", required=["c1"], before=[], after=["c1"], followups=2)
    ]
    report = run(data)
    assert report.metrics["M11"].value == 1 and report.metrics["M12"].value == 0.5
    data["evidence_atoms"][0]["semantic_status"] = "unknown"
    report = run(data)
    assert report.metrics["M11"].value == 0 and report.metrics["M11"].missing_count == 1


def test_requirement_invalid_source_span_prevents_mechanism_pass() -> None:
    data = dataset()
    data["requirements"][0]["source_refs"][0]["quote"] = "nonexistent"
    report = run(data)
    assert report.gates["grounding"].status == "FAIL"
    assert "requirements.source_span" in report.gates["grounding"].failed_assertions


def outcome_dataset() -> dict[str, Any]:
    data = dataset()
    data["expected_participants"] = ["p1", "p2"]
    for pid in data["expected_participants"]:
        groups = dict(adaptive_pre=[], adaptive_post=[], fixed_pre=[], fixed_post=[])
        artifacts = {}
        for group in groups:
            aid, text = f"{pid}-{group}", "new insight"
            artifacts[group] = aid
            data["artifacts"].append(
                dict(
                    artifact_id=aid,
                    kind="reflection",
                    text=text,
                    sha256=hashlib.sha256(text.encode()).hexdigest(),
                )
            )
        for phase in ["pre", "post"]:
            rid = f"{pid}-{phase}"
            missing = phase == "pre"
            data["reflections"].append(
                dict(
                    reflection_id=rid,
                    participant_id=pid,
                    condition="adaptive",
                    phase=phase,
                    text="insight",
                    citation=dict(
                        artifact_id=artifacts[f"adaptive_{phase}"],
                        start=0,
                        end=3,
                        quote="bad" if missing else "new",
                    ),
                    **{
                        key: None if missing else True
                        for key in [
                            "job_relevant",
                            "novel_vs_pre",
                            "specific",
                            "grounded",
                            "independent",
                        ]
                    },
                )
            )
            groups[f"adaptive_{phase}"].append(rid)
        data["participants"].append(
            dict(participant_id=pid, artifact_ids=artifacts, **groups)
        )
    return data


def test_invalid_span_cannot_erase_missing_labels_and_inflate_effect() -> None:
    report = run(outcome_dataset())
    assert report.metrics["M17"].missing_count == 2
    assert report.metrics["M18"].value is None
    assert report.diagnostics["participant_completeness"].value == 0
    assert report.progression == "STOP"
    assert report.diagnostics["outcome_source_errors"].value == 2


def test_claim_cannot_cite_artifacts_unavailable_to_its_case() -> None:
    data = dataset()
    for trial in data["trials"]:
        if trial["case_id"] == "ask":
            trial["raw_output"]["claims"][0]["citation"] = dict(
                artifact_id="judge", start=0, end=9, quote="synthetic"
            )
    report = run(data)
    assert report.metrics["M02"].value == 0.5
    assert report.gates["grounding"].status == "FAIL"
    assert "source.span" in report.trials[0].failed_assertions


def test_even_available_prompt_is_not_claim_evidence() -> None:
    data = dataset()
    data["cases"][0]["input_artifact_ids"].append("prompt")
    data["trials"][0]["raw_output"]["claims"][0]["citation"] = dict(
        artifact_id="prompt", start=0, end=9, quote="synthetic"
    )
    assert run(data).gates["grounding"].status == "FAIL"


def test_critical_decision_error_requires_stop() -> None:
    data = dataset()
    data["cases"][0]["gold"]["severity"] = "critical"
    data["trials"][0]["raw_output"]["action"] = "deepen"
    report = run(data)
    assert report.diagnostics["critical_decision_errors"].value == 1
    assert report.progression == "STOP"
