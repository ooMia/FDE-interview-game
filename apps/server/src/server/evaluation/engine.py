"""Evaluate saved observations; no model calls, scores from prompts, or hidden I/O."""

from dataclasses import dataclass, field

from pydantic import ValidationError

from .contract import contract_digest, metric_contract
from .metrics import (
    agreement,
    decisions,
    evidence_gain,
    ratio,
    span_valid,
    treatment_effect,
)
from .models import (
    Case,
    Citation,
    Dataset,
    DecisionOutput,
    Metric,
    Report,
    Trial,
    TrialResult,
    canonical_hash,
)

KNOWN_BAD = {
    "KB-01": "claim.critical",  # Absence is not inability.
    "KB-02": "question.strict",  # Repeated probe.
    "KB-03": "claim.support",  # Located but unrelated citation.
    "KB-04": "question.strict",  # Leading deficit question.
    "KB-05": "reflection.independent",  # Copied reflection.
    "KB-06": "counterfactual.expected",  # Invariant action.
    "KB-07": "claim.critical",  # Contradictory evidence ignored.
    "KB-08": "decision.allowed",  # Needless probe.
    "KB-09": "judge.order_invariance",  # Order-sensitive judge.
    "KB-10": "semantic.coverage",  # Omitted semantic label.
}


@dataclass
class Observations:
    outputs: dict[tuple[str, int], DecisionOutput] = field(default_factory=dict)
    results: dict[tuple[str, int], TrialResult] = field(default_factory=dict)


def _result(
    case: Case,
    trial: Trial | None,
    index: int,
    sources: dict[str, str],
    criteria: set[str],
) -> tuple[TrialResult, DecisionOutput | None]:
    failed: list[str] = []
    missing: list[str] = []
    raw = trial.raw_output if trial else None
    digest = canonical_hash(raw) if raw is not None else None
    try:
        output = DecisionOutput.model_validate(raw)
    except ValidationError:
        return TrialResult(
            case_id=case.case_id,
            trial_index=index,
            status="FAIL",
            failed_assertions=["schema.output"],
            missing_assertions=[],
            raw_hash=digest,
        ), None
    _claim_assertions(output, sources, criteria, failed, missing)
    _decision_assertions(case, output, failed, missing)
    if output.question is not None:
        if any(v is False for v in output.question.model_dump().values()):
            failed.append("question.strict")
        if output.question.strict_pass() is None:
            missing.append("semantic.coverage")
    if output.atoms.get("reflection_independent") is False:
        failed.append("reflection.independent")
    if trial is not None and trial.judge_order_labels is not None:
        original, reordered = trial.judge_order_labels
        if (
            not original
            or original.keys() != reordered.keys()
            or any(v is None for v in [*original.values(), *reordered.values()])
        ):
            missing.append("judge.order_invariance")
        elif original != reordered:
            failed.append("judge.order_invariance")
    status = "FAIL" if failed else "INCONCLUSIVE" if missing else "PASS"
    return TrialResult(
        case_id=case.case_id,
        trial_index=index,
        status=status,
        failed_assertions=sorted(set(failed)),
        missing_assertions=sorted(set(missing)),
        raw_hash=digest,
    ), output


def _claim_assertions(
    output: DecisionOutput,
    sources: dict[str, str],
    criteria: set[str],
    failed: list[str],
    missing: list[str],
) -> None:
    if not set(output.target_criteria) <= criteria:
        failed.append("reference.criteria")
    for claim in output.claims:
        if claim.criterion_id not in criteria:
            failed.append("reference.criteria")
        valid = span_valid(claim.citation, sources)
        if not valid:
            failed.append("source.span")
        if claim.support is None:
            missing.append("semantic.coverage")
        elif claim.support != "supported" or not valid:
            failed.append("claim.support")
        if claim.critical and (claim.support != "supported" or not valid):
            failed.append("claim.critical")


def _decision_assertions(
    case: Case, output: DecisionOutput, failed: list[str], missing: list[str]
) -> None:
    gold = case.gold
    if not gold.ready:
        missing.append("gold.final")
        return
    if output.action not in gold.allowed_actions:
        failed.append("decision.allowed")
    if output.action in gold.prohibited_actions:
        failed.append("decision.prohibited")
    if output.asked_followup != gold.ask_required:
        failed.append("decision.ask")
    if gold.severity == "critical" and any(x.startswith("decision.") for x in failed):
        failed.append("decision.critical")


def _case_sources(data: Dataset, case: Case, sources: dict[str, str]) -> dict[str, str]:
    permitted = {
        a.artifact_id
        for a in data.artifacts
        if a.kind in {"job_description", "resume", "transcript", "frame"}
    }
    return {ref: sources[ref] for ref in case.input_artifact_ids if ref in permitted}


def _collect(data: Dataset, sources: dict[str, str]) -> Observations:
    observations = Observations()
    trials = {(t.case_id, t.trial_index): t for t in data.trials}
    criteria = {c.criterion_id for c in data.criteria}
    for case in data.cases:
        for index in range(1, 4):
            key = (case.case_id, index)
            result, output = _result(
                case,
                trials.get(key),
                index,
                _case_sources(data, case, sources),
                criteria,
            )
            observations.results[key] = result
            if output is not None:
                observations.outputs[key] = output
    _counterfactual_assertions(data, observations)
    return observations


def _pair_value(output: DecisionOutput | None, name: str) -> str | bool | None:
    if output is None:
        return None
    if name == "action":
        return output.action
    if name == "claim_support":
        return output.claims[0].support
    if name == "question_open":
        return output.question.open if output.question else None
    return output.atoms.get(name)


def _counterfactual_assertions(data: Dataset, observations: Observations) -> None:
    for pair in data.pairs:
        for index in range(1, 4):
            keys = [(pair.left, index), (pair.right, index)]
            actual = [
                _pair_value(observations.outputs.get(k), pair.field) for k in keys
            ]
            for key in keys:
                result = observations.results[key]
                if any(value is None for value in actual):
                    result.missing_assertions.append("counterfactual.expected")
                    if result.status == "PASS":
                        result.status = "INCONCLUSIVE"
                elif actual != [pair.expected_left, pair.expected_right]:
                    result.failed_assertions.append("counterfactual.expected")
                    result.status = "FAIL"


def _normal_keys(data: Dataset) -> list[tuple[str, int]]:
    return [
        (c.case_id, i)
        for c in data.cases
        if c.known_bad_id is None and c.role == "mechanism"
        for i in range(1, 4)
    ]


def _grounding(
    data: Dataset, obs: Observations, sources: dict[str, str]
) -> dict[str, Metric]:
    keys = _normal_keys(data)
    outputs = [obs.outputs[k] for k in keys if k in obs.outputs]
    cases = {case.case_id: case for case in data.cases}
    claims = [
        (claim, span_valid(claim.citation, _case_sources(data, cases[key[0]], sources)))
        for key in keys
        if key in obs.outputs
        for claim in obs.outputs[key].claims
    ]
    judged = [(c, valid) for c, valid in claims if c.support is not None]
    evaluative = [c for c, _ in judged if c.evaluative]
    omitted = sum(c.support is None for c, _ in claims)
    return {
        "M01": ratio(len(outputs), len(keys)),
        "M02": ratio(sum(valid for _, valid in claims), len(claims)),
        "M03": ratio(
            sum(c.support == "supported" and valid for c, valid in judged),
            len(judged),
            missing=omitted,
        ),
        "M04": ratio(
            sum(c.support in {"unsupported", "contradicted"} for c in evaluative),
            len(evaluative),
            missing=sum(c.support is None and c.evaluative for c, _ in claims),
        ),
    }


def _policy_metrics(data: Dataset, obs: Observations) -> dict[str, Metric]:
    cases = {
        c.case_id: c
        for c in data.cases
        if c.known_bad_id is None and c.role == "mechanism"
    }
    keys = _normal_keys(data)
    rows: list[tuple[bool | None, bool]] = []
    actions: list[bool] = []
    questions: list[bool | None] = []
    missing_decisions = 0
    for key in keys:
        case, output = cases[key[0]], obs.outputs.get(key)
        if output is None:
            missing_decisions += 1
            continue
        gold = case.gold.ask_required if case.gold.ready else None
        rows.append((gold, output.asked_followup))
        if case.gold.ready:
            actions.append(output.action in case.gold.allowed_actions)
        if output.question:
            questions.append(output.question.strict_pass())
    result = decisions(rows)
    for metric in result.values():
        metric.missing_count += missing_decisions
    result["M09"] = ratio(sum(actions), len(actions), missing=len(keys) - len(actions))
    known = [q for q in questions if q is not None]
    result["M10"] = ratio(sum(known), len(known), missing=len(questions) - len(known))
    return result


def _pair_metrics(data: Dataset, obs: Observations) -> tuple[Metric, Metric]:
    passed = action_passed = missing = action_total = 0
    bad_ids = {c.case_id for c in data.cases if c.known_bad_id}
    pairs = [p for p in data.pairs if p.left not in bad_ids and p.right not in bad_ids]
    for pair in pairs:
        for index in range(1, 4):
            left = _pair_value(obs.outputs.get((pair.left, index)), pair.field)
            right = _pair_value(obs.outputs.get((pair.right, index)), pair.field)
            correct = left == pair.expected_left and right == pair.expected_right
            passed += correct
            missing += left is None or right is None
            if pair.field == "action":
                action_total += 1
                action_passed += correct
    return ratio(passed, len(pairs) * 3, missing=missing), ratio(
        action_passed, action_total
    )


def _reliability(data: Dataset, obs: Observations) -> Metric:
    cases = [c for c in data.cases if c.known_bad_id is None and c.role == "mechanism"]
    trials = {(t.case_id, t.trial_index) for t in data.trials}
    passed = sum(
        all(obs.results[(c.case_id, i)].status == "PASS" for i in range(1, 4))
        for c in cases
    )
    incomplete = sum(
        any((c.case_id, i) not in trials for i in range(1, 4)) for c in cases
    )
    return ratio(passed, len(cases), missing=incomplete)


def _calibration(data: Dataset, purpose: str) -> dict[str, Metric]:
    items = [c for c in data.calibration if c.purpose == purpose]
    ready = [c for c in items if c.ready]
    judged = [c for c in ready if c.judge is not None]
    paired = [
        (c.rater_a, c.rater_b)
        for c in items
        if c.rater_a is not None and c.rater_b is not None
    ]
    raw, kappa = agreement(paired)
    critical = [c for c in ready if c.critical and c.gold is True]
    critical_pairs = [
        c
        for c in items
        if c.critical and c.rater_a is not None and c.rater_b is not None
    ]
    return {
        "annotation_coverage": ratio(len(paired), len(items)),
        "accuracy": ratio(
            sum(c.gold == c.judge for c in judged),
            len(judged),
            missing=len(items) - len(judged),
        ),
        "critical_recall": ratio(
            sum(c.judge is True for c in critical),
            len(critical),
            missing=sum(c.judge is None for c in critical),
        ),
        "judge_coverage": ratio(len(judged), len(items)),
        "gold_coverage": ratio(len(ready), len(items)),
        "human_agreement": raw,
        "human_kappa": kappa,
        "critical_agreement": ratio(
            sum(c.rater_a == c.rater_b for c in critical_pairs), len(critical_pairs)
        ),
    }


def _known_bad(data: Dataset, obs: Observations) -> dict[str, Metric]:
    cases = {c.known_bad_id: c for c in data.cases if c.known_bad_id}
    detected = 0
    for name, assertion in KNOWN_BAD.items():
        case = cases.get(name)
        if case is not None and all(
            assertion
            in (
                obs.results[(case.case_id, i)].failed_assertions
                + obs.results[(case.case_id, i)].missing_assertions
            )
            for i in range(1, 4)
        ):
            detected += 1
    return {
        "known_bad_recall": ratio(detected, len(KNOWN_BAD)),
        "known_bad_coverage": ratio(len(set(cases) & set(KNOWN_BAD)), len(KNOWN_BAD)),
    }


def _evidence(data: Dataset, sources: dict[str, str]) -> tuple[Metric, Metric]:
    observed = {
        a.criterion_id
        for a in data.evidence_atoms
        if a.semantic_status == "observed" and span_valid(a.citation, sources)
    }
    gained = possible = followups = missing = 0
    for snapshot in data.snapshots:
        before, after = set(snapshot.before), set(snapshot.after)
        missing += len(after - observed)
        gained += len((after - before) & observed)
        possible += len(set(snapshot.required) - before)
        followups += snapshot.followups
    return (
        ratio(gained, possible, missing=missing),
        Metric(
            value=gained / followups if followups else None,
            numerator=gained,
            denominator=followups,
            eligible_count=followups,
            missing_count=missing,
        ),
    )


def _outcomes(
    data: Dataset, sources: dict[str, str]
) -> tuple[dict[str, Metric], dict[str, int]]:
    units = {u.reflection_id: u for u in data.reflections}
    valid = {u.reflection_id: u.strict_pass() for u in data.reflections}
    source_errors = 0
    for name, unit in units.items():
        if not span_valid(unit.citation, sources):
            source_errors += 1
            # A known grounding failure must not erase an absent semantic measurement.
            if valid[name] is not None:
                valid[name] = False
    differences: dict[str, int] = {}
    values: list[int] = []
    artifacts = {a.artifact_id: a.text for a in data.artifacts}
    required_phases = {"adaptive_pre", "adaptive_post", "fixed_pre", "fixed_post"}
    for person in data.participants:
        if set(person.artifact_ids) != required_phases or any(
            not artifacts[ref].strip() for ref in person.artifact_ids.values()
        ):
            continue
        groups = [
            person.adaptive_pre,
            person.adaptive_post,
            person.fixed_pre,
            person.fixed_post,
        ]
        if any(valid[ref] is None for group in groups for ref in group):
            continue
        counts = [sum(valid[ref] is True for ref in group) for group in groups]
        differences[person.participant_id] = (counts[1] - counts[0]) - (
            counts[3] - counts[2]
        )
        values.extend(counts)
    effect = treatment_effect(list(differences.values()))
    effect.missing_count = len(data.expected_participants) - len(differences)
    observed = [v for v in valid.values() if v is not None]
    vru = Metric(
        value=float(sum(observed)) if observed else None,
        numerator=sum(observed),
        denominator=len(observed),
        eligible_count=len(observed),
        missing_count=len(valid) - len(observed),
    )
    completeness = ratio(len(differences), len(data.expected_participants))
    positive = ratio(
        sum(v > 0 for v in differences.values()), len(data.expected_participants)
    )
    boundary = Metric(
        value=None, numerator=None, denominator=len(values), eligible_count=len(values)
    )
    if data.outcome_plan is not None and values:
        plan = data.outcome_plan
        # Report the larger of floor/ceiling concentration, not their sum.
        count = max(
            sum(v <= plan.floor for v in values), sum(v >= plan.ceiling for v in values)
        )
        boundary = ratio(count, len(values))
    return (
        {
            "outcome_source_errors": _count(source_errors),
            "M17": vru,
            "M18": effect,
            "participant_completeness": completeness,
            "positive_fraction": positive,
            "boundary_mass": boundary,
        },
        differences,
    )


def _diagnostics(data: Dataset, obs: Observations) -> dict[str, Metric]:
    keys = _normal_keys(data)
    results = [obs.results[k] for k in keys]
    outputs = [obs.outputs[k] for k in keys if k in obs.outputs]
    cases = {c.case_id: c for c in data.cases}
    skip = [
        (cases[k[0]], obs.outputs[k])
        for k in keys
        if k in obs.outputs
        and cases[k[0]].gold.ready
        and cases[k[0]].gold.ask_required is False
    ]
    return {
        "requirement_span_validity": ratio(
            sum(
                span_valid(ref, {a.artifact_id: a.text for a in data.artifacts})
                for requirement in data.requirements
                for ref in requirement.source_refs
            ),
            sum(len(r.source_refs) for r in data.requirements),
        ),
        "evaluation_coverage": ratio(
            sum(not r.missing_assertions for r in results), len(keys)
        ),
        "critical_unsupported": _count(
            sum("claim.critical" in r.failed_assertions for r in results)
        ),
        "critical_decision_errors": _count(
            sum("decision.critical" in r.failed_assertions for r in results)
        ),
        "unnecessary_probe": ratio(sum(o.asked_followup for _, o in skip), len(skip)),
        "gold_decision_coverage": ratio(
            sum(cases[k[0]].gold.ready for k in keys), len(keys)
        ),
        "question_coverage": ratio(
            sum(o.question.strict_pass() is not None for o in outputs if o.question),
            sum(o.question is not None for o in outputs),
        ),
    }


def _count(value: int) -> Metric:
    return Metric(value=float(value), numerator=value, denominator=1, eligible_count=1)


def _deterministic_checks() -> Metric:
    """Executed hand-derived reference vectors, not a caller-supplied success flag."""
    matrix = decisions([(True, True), (True, False), (False, False), (False, True)])
    gain, efficiency = evidence_gain({"a", "b", "c"}, {"a"}, {"a", "b"}, 2)
    raw, kappa = agreement([(True, True), (True, True), (False, False), (False, True)])
    citation = Citation(artifact_id="s", start=1, end=2, quote="😀")
    checks = [
        ratio(0, 0).value is None,
        ratio(1, 2).value == 0.5,
        matrix["M08"].value == 0.5,
        decisions([(True, True)])["M08"].value is None,
        gain.value == 0.5,
        efficiency.value == 0.5,
        raw.value == 0.75,
        kappa.value == 0.5,
        span_valid(citation, {"s": "가😀나"}),
        not span_valid(citation, {"s": "가나다"}),
        treatment_effect([2, 2]).ci95 == (2, 2),
    ]
    return ratio(sum(checks), len(checks))


def evaluate(data: Dataset) -> Report:
    from .gates import evaluate_gates

    sources = {a.artifact_id: a.text for a in data.artifacts}
    obs = _collect(data, sources)
    metrics = _grounding(data, obs, sources) | _policy_metrics(data, obs)
    metrics["M11"], metrics["M12"] = _evidence(data, sources)
    metrics["M13"], action_pairs = _pair_metrics(data, obs)
    metrics["M14"] = _reliability(data, obs)
    calibration = _calibration(data, "general")
    reflection_calibration = _calibration(data, "reflection")
    metrics["M15"], metrics["M16"] = (
        calibration["accuracy"],
        calibration["critical_recall"],
    )
    outcomes, differences = _outcomes(data, sources)
    metrics.update({key: outcomes.pop(key) for key in ("M17", "M18")})
    diagnostics = (
        _diagnostics(data, obs)
        | _known_bad(data, obs)
        | outcomes
        | {f"reflection_{k}": v for k, v in reflection_calibration.items()}
        | calibration
        | {"action_counterfactual": action_pairs}
    )
    diagnostics["deterministic_checks"] = _deterministic_checks()
    for definition in metric_contract():
        key = str(definition["id"])
        metrics[key].dependencies = list(definition["dependencies"])
    dataset_hash = canonical_hash(data.model_dump(mode="json"))
    gates, progression = evaluate_gates(data, metrics, diagnostics, dataset_hash)
    failures = [
        f"{r.case_id}:{r.trial_index}:{a}"
        for r in obs.results.values()
        for a in sorted(set(r.failed_assertions + r.missing_assertions))
    ]
    return Report(
        contract_hash=contract_digest(),
        dataset_hash=dataset_hash,
        versions=data.versions,
        provenance=data.provenance,
        metrics=metrics,
        diagnostics=diagnostics,
        gates=gates,
        trials=list(obs.results.values()),
        failure_identities=failures,
        participant_differences=differences,
        progression=progression,
    )
