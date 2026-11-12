"""Conjunctive gates: known failures dominate, absent evidence never passes."""

from datetime import datetime
from typing import Literal

from pydantic import ValidationError

from .contract import POLICY
from .models import Dataset, Gate, Metric, OutcomePlan, Registration, canonical_hash

Operator = Literal["ge", "le", "eq", "gt", "lt"]


def _compare(value: float, op: Operator, target: float) -> bool:
    return {
        "ge": value >= target,
        "le": value <= target,
        "eq": value == target,
        "gt": value > target,
        "lt": value < target,
    }[op]


class Checks:
    def __init__(self) -> None:
        self.failed: list[str] = []
        self.missing: list[str] = []

    def metric(self, name: str, metric: Metric, op: Operator, target: float) -> None:
        if metric.value is None:
            self.missing.append(name)
        elif not _compare(metric.value, op, target):
            self.failed.append(name)

    def evidence(self, name: str, present: bool) -> None:
        if not present:
            self.missing.append(name)

    def prerequisite(self, name: str, gate: Gate) -> None:
        if gate.status == "FAIL":
            self.failed.append(name)
        elif gate.status != "PASS":
            self.missing.append(name)

    def finish(self) -> Gate:
        status = "FAIL" if self.failed else "INCONCLUSIVE" if self.missing else "PASS"
        return Gate(
            status=status,
            failed_assertions=sorted(set(self.failed)),
            missing_assertions=sorted(set(self.missing)),
        )


def _oracle(data: Dataset, diagnostics: dict[str, Metric]) -> Gate:
    checks = Checks()
    checks.evidence("gold.independent_humans", data.provenance == "human_adjudicated")
    protocol = data.human_protocol
    checks.evidence(
        "gold.protocol",
        protocol is not None and protocol.independent and protocol.held_out,
    )
    policy = POLICY["G0"]
    for name, threshold in policy.items():
        checks.metric(
            name,
            diagnostics["accuracy" if name == "judge_accuracy" else name],
            "ge",
            threshold,
        )
    checks.metric("annotation_coverage", diagnostics["annotation_coverage"], "eq", 1)
    checks.metric("gold_coverage", diagnostics["gold_coverage"], "eq", 1)
    complete = diagnostics["known_bad_coverage"].value == 1
    checks.evidence("known_bad.complete_registry", complete)
    if complete:
        checks.metric(
            "known_bad.detected_all_3", diagnostics["known_bad_recall"], "eq", 1
        )
    checks.evidence("sources.required_artifacts", _required_artifacts(data))
    return checks.finish()


def _required_artifacts(data: Dataset) -> bool:
    required = {
        "job_description",
        "resume",
        "frame",
        "transcript",
        "prompt",
        "model",
        "gold",
        "judge",
    }
    kinds = {a.kind for a in data.artifacts if a.text.strip()}
    return required <= kinds


def _mechanism(
    metrics: dict[str, Metric], diagnostics: dict[str, Metric], oracle: Gate
) -> dict[str, Gate]:
    policy = POLICY["G1"]
    ground = Checks()
    ground.metric(
        "requirements.source_span", diagnostics["requirement_span_validity"], "eq", 1
    )
    for name, key, threshold in [
        ("schema", "M01", 1.0),
        ("span", "M02", 1.0),
        ("support", "M03", policy["support"]),
    ]:
        ground.metric(name, metrics[key], "ge", threshold)
    ground.metric("critical_unsupported", diagnostics["critical_unsupported"], "eq", 0)
    ground.evidence("claim.semantic_coverage", metrics["M03"].missing_count == 0)
    decision = Checks()
    decision.metric(
        "balanced_accuracy", metrics["M08"], "ge", policy["balanced_accuracy"]
    )
    decision.metric("action_match", metrics["M09"], "ge", policy["action_match"])
    decision.metric(
        "critical_decision_errors", diagnostics["critical_decision_errors"], "eq", 0
    )
    decision.metric(
        "gold_decision_coverage", diagnostics["gold_decision_coverage"], "eq", 1
    )
    question = Checks()
    question.metric("strict_question", metrics["M10"], "ge", policy["question"])
    question.evidence("question.semantic_coverage", metrics["M10"].missing_count == 0)
    question.metric("counterfactual", metrics["M13"], "ge", policy["counterfactual"])
    question.metric(
        "action_counterfactual",
        diagnostics["action_counterfactual"],
        "ge",
        policy["counterfactual"],
    )
    question.metric(
        "unnecessary_probe",
        diagnostics["unnecessary_probe"],
        "le",
        policy["unnecessary_probe"],
    )
    reliability = Checks()
    if metrics["M14"].missing_count == 0:
        reliability.metric("pass_power_3", metrics["M14"], "ge", policy["reliability"])
    reliability.evidence("trial.complete_schedule", metrics["M14"].missing_count == 0)
    reliability.evidence(
        "known_bad.complete_registry", diagnostics["known_bad_coverage"].value == 1
    )
    if diagnostics["known_bad_coverage"].value == 1:
        reliability.metric(
            "known_bad.detected_all_3", diagnostics["known_bad_recall"], "eq", 1
        )
    gates = {
        "grounding": ground.finish(),
        "decision": decision.finish(),
        "question": question.finish(),
        "reliability": reliability.finish(),
    }
    mechanism = Checks()
    mechanism.prerequisite("G0", oracle)
    for name, gate in gates.items():
        mechanism.prerequisite(name, gate)
    mechanism.metric("evaluation_coverage", diagnostics["evaluation_coverage"], "eq", 1)
    gates["G1"] = mechanism.finish()
    return gates


def _pilot(
    metrics: dict[str, Metric], diagnostics: dict[str, Metric], g1: Gate
) -> tuple[Gate, str]:
    checks = Checks()
    checks.prerequisite("G1", g1)
    policy = POLICY["G2"]
    checks.metric(
        "critical_decision_errors", diagnostics["critical_decision_errors"], "eq", 0
    )
    checks.metric(
        "outcome_source_errors", diagnostics["outcome_source_errors"], "eq", 0
    )
    checks.metric(
        "participant_completeness",
        diagnostics["participant_completeness"],
        "ge",
        policy["completeness"],
    )
    checks.metric("critical_unsupported", diagnostics["critical_unsupported"], "eq", 0)
    checks.metric(
        "positive_fraction",
        diagnostics["positive_fraction"],
        "ge",
        policy["positive_fraction"],
    )
    checks.metric("mean_effect", metrics["M18"], "gt", 0)
    checks.metric(
        "reflection_judge_accuracy",
        diagnostics["reflection_accuracy"],
        "ge",
        policy["reflection_judge_accuracy"],
    )
    checks.metric(
        "reflection_judge_coverage",
        diagnostics["reflection_judge_coverage"],
        "ge",
        0.90,
    )
    checks.metric(
        "boundary_mass",
        diagnostics["boundary_mass"],
        "lt",
        policy["boundary_mass_exclusive"],
    )
    gate = checks.finish()
    if any(
        diagnostics[name].value
        for name in (
            "critical_unsupported",
            "critical_decision_errors",
            "outcome_source_errors",
        )
    ):
        progression = "STOP"
    elif gate.status == "PASS":
        progression = "PROCEED"
    elif gate.status == "FAIL":
        progression = "REDESIGN"
    else:
        progression = "INCONCLUSIVE"
    return gate, progression


def analysis_hash(data: Dataset) -> str:
    """Hash observed outcome data, excluding the analysis manifest that cites it."""
    ids = {r.citation.artifact_id for r in data.reflections}
    ids |= {ref for person in data.participants for ref in person.artifact_ids.values()}
    return canonical_hash(
        {
            "reflections": [r.model_dump(mode="json") for r in data.reflections],
            "participants": [p.model_dump(mode="json") for p in data.participants],
            "expected_participants": data.expected_participants,
            "artifacts": [
                a.model_dump(mode="json")
                for a in data.artifacts
                if a.artifact_id in ids
            ],
        }
    )


def _registration(data: Dataset, plan: OutcomePlan, checks: Checks) -> None:
    artifact = next(
        (a for a in data.artifacts if a.artifact_id == plan.registration_artifact_id),
        None,
    )
    checks.evidence("preregistration.artifact", artifact is not None)
    if artifact is None:
        return
    if artifact.kind != "preregistration":
        checks.failed.append("preregistration.artifact_kind")
        return
    try:
        registered = Registration.model_validate_json(artifact.text)
    except ValidationError:
        checks.failed.append("preregistration.artifact_schema")
        return
    expected = plan.model_dump(
        include={
            "floor",
            "ceiling",
            "planned_n",
            "minimum_effect",
            "method",
            "endpoint",
        }
    )
    expected["registered_at"] = plan.preregistered_at
    if registered.model_dump() != expected:
        checks.failed.append("preregistration.plan_binding")


def _confirmatory(data: Dataset, metrics: dict[str, Metric], g2: Gate) -> Gate:
    checks = Checks()
    checks.prerequisite("G2", g2)
    plan = data.outcome_plan
    checks.evidence("preregistration.present", plan is not None)
    if plan is None:
        return checks.finish()
    _registration(data, plan, checks)
    try:
        registered = datetime.fromisoformat(plan.preregistered_at)
        first = datetime.fromisoformat(plan.first_outcome_at)
        valid_time = (
            registered.tzinfo is not None
            and first.tzinfo is not None
            and registered < first
        )
    except ValueError:
        valid_time = False
    if not valid_time:
        checks.failed.append("preregistration.before_outcomes")
    if plan.analysis_dataset_hash != analysis_hash(data):
        checks.failed.append("analysis.dataset_hash")
    effect = metrics["M18"]
    checks.evidence("analysis.complete_participants", effect.missing_count == 0)
    checks.evidence("analysis.planned_sample", effect.eligible_count >= plan.planned_n)
    if effect.ci95 is None:
        checks.missing.append("analysis.ci95")
    elif effect.ci95[0] <= plan.minimum_effect:
        checks.failed.append("analysis.lower95_above_minimum")
    return checks.finish()


def evaluate_gates(
    data: Dataset,
    metrics: dict[str, Metric],
    diagnostics: dict[str, Metric],
    dataset_hash: str,
) -> tuple[dict[str, Gate], str]:
    # The full dataset hash is retained by Report; outcome manifests cite analysis_hash.
    del dataset_hash
    g0 = _oracle(data, diagnostics)
    gates = {"G0": g0} | _mechanism(metrics, diagnostics, g0)
    gates["G2"], progression = _pilot(metrics, diagnostics, gates["G1"])
    gates["G3"] = _confirmatory(data, metrics, gates["G2"])
    return gates, progression
