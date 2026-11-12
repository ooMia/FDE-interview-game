"""Versioned, assumption-based development criteria; never human certification.

The caller explicitly assumes B is a human rater for statistical calculations.
Actual annotation origins remain unchanged in every retained source artifact.
"""

from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .collection import verify_collection
from .contract import contract_digest
from .engine import evaluate
from .gates import Checks, _mechanism
from .metrics import agreement, ratio
from .models import Dataset, Metric, canonical_hash, canonical_json

VERSION = "0.2.0"
PROFILE = "assumed-human-development"
ASSUMPTIONS = {
    "B_treated_as_human_for_statistics": True,
    "actual_human_validation_established": False,
    "criteria_fitted_to_reference_data": True,
}
LIMITATIONS = [
    "B is assumed human for calculation; its actual source may be synthetic.",
    "In-sample baseline establishment is not independent human or held-out validation.",
    "Unresolved labels remain unresolved; synthetic labels are not human gold.",
    "Judge calibration is deferred and is not a development G0 prerequisite.",
    "Development PASS permits implementation and model integration only.",
]
FLOORS = (
    "pair_coverage",
    "critical_pair_coverage",
    "raw_agreement",
    "kappa",
    "critical_agreement",
    "positive_agreement",
    "negative_agreement",
    "candidate_gold_coverage",
    "exact_match_all",
)
CEILINGS = ("unresolved_rate", "dispute_rate")


def _statistics(bundle: dict[str, Any]) -> dict[str, Any]:
    records = bundle["calibration"]
    paired = [
        r for r in records if r["rater_a"] is not None and r["rater_b"] is not None
    ]
    critical = [r for r in records if r["critical"]]
    cp = [r for r in paired if r["critical"]]
    raw, kappa = agreement([(r["rater_a"], r["rater_b"]) for r in paired])
    yy, yn, ny, nn = [
        sum((r["rater_a"], r["rater_b"]) == pair for r in paired)
        for pair in [(True, True), (True, False), (False, True), (False, False)]
    ]
    n, p = len(records), len(paired)
    ready = [r for r in records if r["status"] in {"agreed", "adjudicated"}]
    judged = [r for r in ready if r["judge"] is not None]
    positive = [r for r in ready if r["critical"] and r["gold"] is True]
    judged_positive = [r for r in positive if r["judge"] is not None]
    rates = {
        "pair_coverage": ratio(p, n),
        "critical_pair_coverage": ratio(len(cp), len(critical)),
        "raw_agreement": raw,
        "critical_agreement": ratio(
            sum(r["rater_a"] == r["rater_b"] for r in cp), len(cp)
        ),
        "positive_agreement": ratio(2 * yy, 2 * yy + yn + ny),
        "negative_agreement": ratio(2 * nn, 2 * nn + yn + ny),
        "candidate_gold_coverage": ratio(len(ready), n),
        "exact_match_all": ratio(yy + nn, n),
        "unresolved_rate": ratio(n - len(ready), n),
        "dispute_rate": ratio(yn + ny, n),
        "judge_coverage": ratio(len(judged), n),
        "judge_accuracy": ratio(
            sum(r["judge"] == r["gold"] for r in judged),
            len(judged),
            missing=n - len(judged),
        ),
        "judge_critical_recall": (
            ratio(
                sum(r["judge"] is True for r in judged_positive),
                len(positive),
                missing=len(positive) - len(judged_positive),
            )
            if judged_positive
            else Metric(
                value=None,
                numerator=0,
                denominator=len(positive),
                eligible_count=len(positive),
                missing_count=len(positive),
            )
        ),
    }
    # Symmetric agreement doubles weights algebraically, not independent trials.
    # Do not attach binomial Wilson intervals to those weighted denominators.
    for name in ("positive_agreement", "negative_agreement"):
        rates[name] = rates[name].model_copy(update={"eligible_count": p, "ci95": None})
    return {
        **{name: metric.value for name, metric in rates.items()},
        "agreement_interval_method": "omitted_for_symmetric_paired_agreement",
        "agreement_formulas": {
            "positive": "2*yy/(2*yy+yn+ny)",
            "negative": "2*nn/(2*nn+yn+ny)",
        },
        "kappa": kappa.value,
        "counts": {
            "total": n,
            "paired": p,
            "critical": len(critical),
            "critical_paired": len(cp),
            "agreed": yy + nn,
            "disputed": yn + ny,
            "unresolved": n - len(ready),
        },
        "contingency": {
            "A_yes_B_yes": yy,
            "A_yes_B_no": yn,
            "A_no_B_yes": ny,
            "A_no_B_no": nn,
        },
        "measurements": {
            name: metric.model_dump(mode="json")
            for name, metric in (rates | {"kappa": kappa}).items()
        },
    }


def _origins(bundle: dict[str, Any]) -> dict[str, str]:
    origins = {r["reviewer_id"]: r["annotation_origin"] for r in bundle["originals"]}
    return {
        "A": origins[bundle["roles"]["left"]],
        "B": origins[bundle["roles"]["right"]],
    }


def freeze_baseline(
    collection: dict[str, Any], version: str, *, assume_b_human: bool
) -> dict[str, Any]:
    if not assume_b_human:
        raise ValueError("Explicit B-as-human assumption is required")
    if not version.strip():
        raise ValueError("A baseline version is required")
    verified = verify_collection(collection)
    if _origins(verified)["A"] != "human":
        raise ValueError("Actual A origin must be human; only B is assumed human")
    stats = _statistics(verified)
    if any(stats[name] is None for name in FLOORS + CEILINGS):
        raise ValueError("Reference has insufficient paired/class/critical coverage")
    payload = {
        "contract_version": VERSION,
        "profile": PROFILE,
        "baseline_version": version,
        "study_hash": verified["study_hash"],
        "roles": verified["roles"],
        "assumptions": ASSUMPTIONS.copy(),
        "actual_origins": _origins(verified),
        "statistics": stats,
        "floors": {name: stats[name] for name in FLOORS},
        "ceilings": {name: stats[name] for name in CEILINGS},
        "reference_collection": deepcopy(verified),
        "limitations": LIMITATIONS.copy(),
    }
    return payload | {"baseline_hash": canonical_hash(payload)}


def evaluate_development(
    baseline: dict[str, Any],
    collection: dict[str, Any],
    data: Dataset,
    *,
    baseline_hash: str,
    assume_b_human: bool,
) -> dict[str, Any]:
    if not assume_b_human:
        raise ValueError("Explicit B-as-human assumption is required")
    reconstructed = freeze_baseline(
        baseline["reference_collection"],
        baseline["baseline_version"],
        assume_b_human=True,
    )
    if baseline != reconstructed or baseline_hash != reconstructed["baseline_hash"]:
        raise ValueError("Baseline differs from the pinned reference and thresholds")
    current = verify_collection(collection)
    if current["study_hash"] != baseline["study_hash"]:
        raise ValueError("A changed source/rubric snapshot requires a new baseline")
    if any(
        current["roles"][role] != baseline["roles"][role] for role in ("left", "right")
    ):
        raise ValueError("Changed rater roles require a new baseline")
    if _origins(current) != baseline["actual_origins"]:
        raise ValueError("Changed actual origins require a new baseline")
    stats = _statistics(current)
    checks = Checks()
    for name, target in baseline["floors"].items():
        checks.metric(
            name,
            Metric(value=stats[name], numerator=None, denominator=0, eligible_count=0),
            "ge",
            target,
        )
    for name, target in baseline["ceilings"].items():
        checks.metric(
            name,
            Metric(value=stats[name], numerator=None, denominator=0, eligible_count=0),
            "le",
            target,
        )
    legacy = evaluate(data)
    for name in ("deterministic_checks", "known_bad_coverage", "known_bad_recall"):
        checks.metric(name, legacy.diagnostics[name], "eq", 1)
    g0 = checks.finish()
    mechanism = _mechanism(legacy.metrics, legacy.diagnostics, g0)
    return {
        "contract_version": VERSION,
        "profile": PROFILE,
        "contract_hash": canonical_hash(
            {
                "version": VERSION,
                "legacy": contract_digest(),
                "baseline": baseline_hash,
                "assumptions": ASSUMPTIONS,
            }
        ),
        "baseline_version": baseline["baseline_version"],
        "baseline_hash": baseline_hash,
        "study_hash": current["study_hash"],
        "dataset_hash": legacy.dataset_hash,
        "dataset_provenance": data.provenance,
        "baseline_relation": "establishment_on_reference_data"
        if current == baseline["reference_collection"]
        else "regression_comparison",
        "assumptions": ASSUMPTIONS.copy(),
        "actual_origins": _origins(current),
        "statistics": stats,
        "floors": baseline["floors"].copy(),
        "ceilings": baseline["ceilings"].copy(),
        "gates": {
            "G0": g0.model_dump(mode="json"),
            **{name: gate.model_dump(mode="json") for name, gate in mechanism.items()},
        },
        "permission": {
            "model_connection": g0.status == "PASS",
            "web_implementation": g0.status == "PASS",
            "G1_development": g0.status == "PASS",
            "human_validated_claim": False,
            "user_effect_claim": False,
        },
        "deferred": [
            "independent_human_gold",
            "held_out_validation",
            "judge_calibration",
            "unresolved_labels",
            "G2_G3_user_effect_evidence",
        ],
        "limitations": LIMITATIONS.copy(),
        "legacy_human_protocol_report": legacy.model_dump(mode="json"),
    }


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("collection", type=Path)
    freeze.add_argument("--version", required=True)
    freeze.add_argument("--assume-b-human", action="store_true", required=True)
    freeze.add_argument("--output", type=Path, required=True)
    run = sub.add_parser("evaluate")
    run.add_argument("baseline", type=Path)
    run.add_argument("collection", type=Path)
    run.add_argument("dataset", type=Path)
    run.add_argument("--baseline-sha256", required=True)
    run.add_argument("--assume-b-human", action="store_true", required=True)
    run.add_argument("--gate", choices=["G0", "G1"], default="G0")
    run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            result = freeze_baseline(
                _read(args.collection), args.version, assume_b_human=args.assume_b_human
            )
            code = 0
        else:
            data = Dataset.model_validate(_read(args.dataset))
            result = evaluate_development(
                _read(args.baseline),
                _read(args.collection),
                data,
                baseline_hash=args.baseline_sha256,
                assume_b_human=args.assume_b_human,
            )
            code = {"PASS": 0, "FAIL": 1, "INCONCLUSIVE": 2}[
                result["gates"][args.gate]["status"]
            ]
        serialized = canonical_json(result) + "\n"
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(serialized)
        sys.stdout.write(serialized)
        return code
    except (OSError, ValueError, KeyError, TypeError, ValidationError) as exc:
        sys.stderr.write(
            canonical_json({"status": "INVALID", "error_type": type(exc).__name__})
            + "\n"
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
