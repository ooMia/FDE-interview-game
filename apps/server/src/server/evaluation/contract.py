"""Frozen measurement policy; caller thresholds cannot override it."""

from typing import TypedDict

from .models import canonical_hash


class MetricDefinition(TypedDict):
    id: str
    name: str
    definition: str
    formula: str
    grader_type: str
    dependencies: list[str]
    applicability: str
    missing_rule: str


CONTRACT_VERSION = "0.1.0"
IMPLEMENTATION_REVISION = 1

# Formula text is part of the report's contract digest.
_DEFINITIONS = [
    ("Schema Compliance", "valid_outputs / expected_outputs", "D", ["raw_output"]),
    ("Span Validity", "exact_nonempty_spans / citations", "D", ["sources", "offsets"]),
    (
        "Claim Support Rate",
        "valid_span_supported / evaluable_claims",
        "D+J",
        ["M02", "support_labels"],
    ),
    (
        "Unsupported Assertion Rate",
        "(unsupported + contradicted) / evaluative_claims",
        "D+J",
        ["support_labels"],
    ),
    ("Ask Precision", "TP / (TP + FP)", "D+H", ["gold_ask", "actual_ask"]),
    ("Ask Recall", "TP / (TP + FN)", "D+H", ["gold_ask", "actual_ask"]),
    ("Skip Specificity", "TN / (TN + FP)", "D+H", ["gold_ask", "actual_ask"]),
    ("Balanced Decision Accuracy", "(M06 + M07) / 2", "C", ["M06", "M07"]),
    (
        "Action Match Rate",
        "allowed_action_matches / adjudicated_actions",
        "D+H",
        ["gold_actions", "actual_action"],
    ),
    (
        "Strict Question Pass",
        "all_six_labels_true / evaluable_questions",
        "J+C",
        ["question_labels"],
    ),
    (
        "Evidence Gain",
        "len(after - before) / len(required - before)",
        "D+J+H",
        ["criteria", "evidence_snapshots"],
    ),
    (
        "Evidence Efficiency",
        "len(after - before) / followups",
        "C",
        ["M11", "followup_count"],
    ),
    (
        "Counterfactual Sensitivity",
        "both_expected_values_match / expected_pair_trials",
        "D+H+J",
        ["counterfactual_pairs", "atomic_observations"],
    ),
    (
        "Trial Reliability",
        "cases_with_exactly_3_passing_trials / expected_cases",
        "D+C",
        ["trial_assertions", "trial_schedule"],
    ),
    (
        "Judge Accuracy",
        "judge_gold_matches / judged_calibration_items",
        "H+J",
        ["independent_gold", "judge_labels"],
    ),
    (
        "Critical Error Recall",
        "detected_critical_errors / gold_critical_errors",
        "H+J",
        ["independent_gold", "critical_labels"],
    ),
    (
        "Valid Reflection Units",
        "sum(job_relevant & novel & specific & grounded & independent)",
        "D+J",
        ["reflection_units", "pre_post_artifacts"],
    ),
    (
        "Adaptive Treatment Effect",
        "mean((Apost-Apre)-(Fpost-Fpre))",
        "X",
        ["M17", "paired_pre_post"],
    ),
]


_MEASUREMENT_RULES = [
    (
        "All scheduled mechanism outputs",
        "Missing output is a schema failure, never removed from denominator",
    ),
    (
        "Citations in schema-valid mechanism outputs",
        (
            "No citations returns null; "
            "malformed/nonempty/bounds/exactness failures remain in "
            "denominator"
        ),
    ),
    (
        "Atomic mechanism claims with support judgment",
        "unknown remains eligible; missing/abstain reduces coverage and blocks G1",
    ),
    (
        "Evaluative atomic claims with support judgment",
        "unknown is not contradicted/unsupported; missing reduces coverage",
    ),
    (
        "Asked decisions with final ask/skip gold",
        "Unfinalized gold reduces coverage; no positive decisions returns null",
    ),
    (
        "Gold-positive decisions",
        "No gold-positive class returns null; missing output remains a schema failure",
    ),
    (
        "Gold-negative decisions",
        "No gold-negative class returns null; missing output remains a schema failure",
    ),
    (
        "Both ask-positive and ask-negative classes exist",
        "Either M06/M07 null makes M08 null",
    ),
    (
        "Decisions with finalized allowed-action sets",
        "Unfinalized gold is not guessed and blocks G1",
    ),
    (
        "Followup questions only; move_on is structurally N/A",
        (
            "Missing any required label excludes question from primary "
            "rate, reports missing_count and blocks G1"
        ),
    ),
    (
        "Declared cumulative evidence snapshots",
        (
            "No missing-before criteria returns null; claimed "
            "observations without located observed atoms count as missing"
            " evidence"
        ),
    ),
    (
        "Declared followup questions in snapshots",
        "No followups returns null; independent of bounded ratio",
    ),
    (
        "Predeclared non-known-bad pairs, each scheduled 3 times",
        "Missing side is not removed from denominator; both expected values must match",
    ),
    (
        "Mechanism cases, excluding oracle probes and known-bad controls",
        (
            "Exactly indices 1,2,3 required; no cases returns null and "
            "incomplete cases cannot pass"
        ),
    ),
    (
        "Finalized calibration gold with non-abstaining judge",
        (
            "Abstain/missing is excluded from accuracy but retained in "
            "judge/gold coverage gates"
        ),
    ),
    (
        "Finalized critical-error-positive calibration items",
        (
            "Abstain/missing remains in denominator as not detected; no "
            "critical errors returns null"
        ),
    ),
    (
        "Assigned reflection units with source spans and five required labels",
        (
            "Missing label is not zero; copied/nonindependent unit is "
            "invalid; no evaluable units returns null"
        ),
    ),
    (
        "Complete expected participants with four outcome artifacts",
        (
            "Missing artifacts/labels reduce participant coverage; no "
            "complete pairs returns null; CI requires at least two pairs"
        ),
    ),
]


def metric_contract() -> list[MetricDefinition]:
    return [
        MetricDefinition(
            id=f"M{i:02}",
            name=name,
            definition=name,
            formula=formula,
            grader_type=grader,
            dependencies=dependencies.copy(),
            applicability=_MEASUREMENT_RULES[i - 1][0],
            missing_rule=_MEASUREMENT_RULES[i - 1][1],
        )
        for i, (name, formula, grader, dependencies) in enumerate(_DEFINITIONS, 1)
    ]


POLICY = {
    "contract_version": CONTRACT_VERSION,
    "implementation_revision": IMPLEMENTATION_REVISION,
    "trials_per_case": 3,
    "G0": {
        "deterministic_checks": 1.0,
        "human_agreement": 0.85,
        "human_kappa": 0.70,
        "critical_agreement": 0.90,
        "judge_accuracy": 0.90,
        "critical_recall": 1.0,
        "judge_coverage": 0.90,
    },
    "G1": {
        "schema": 1.0,
        "span": 1.0,
        "support": 0.95,
        "balanced_accuracy": 0.85,
        "action_match": 0.85,
        "question": 0.80,
        "counterfactual": 0.80,
        "unnecessary_probe": 0.15,
        "reliability": 0.80,
        "evaluation_coverage": 1.0,
    },
    "G2": {
        "completeness": 0.90,
        "positive_fraction": 2 / 3,
        "reflection_judge_accuracy": 0.90,
        "boundary_mass_exclusive": 0.80,
    },
    "G3": {
        "method": "paired-bootstrap-percentile-v1",
        "seed": 0,
        "resamples": 10000,
        "endpoint": "VRU_difference_in_differences",
    },
}


def contract_digest() -> str:
    return canonical_hash({"metrics": metric_contract(), "policy": POLICY})
