"""Offline, deterministic JSON evaluation entry point."""

import argparse
import json
import sys
from importlib.resources import files
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .contract import POLICY, contract_digest, metric_contract
from .engine import evaluate
from .gates import analysis_hash
from .models import Dataset, canonical_json


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def load_dataset(text: str) -> Dataset:
    value = json.loads(
        text, object_pairs_hook=_unique_object, parse_constant=_invalid_constant
    )
    return Dataset.model_validate(value)


def _self_test() -> dict[str, object]:
    data = load_dataset(
        files(__package__).joinpath("fixtures/synthetic-v1.json").read_text()
    )
    report = evaluate(data)
    checks = {
        "known_bad": report.diagnostics["known_bad_recall"].value == 1,
        "counterfactual": report.metrics["M13"].value == 1,
        "repeats": report.metrics["M14"].value == 1,
        "no_false_readiness": report.gates["G1"].status == "INCONCLUSIVE",
        "determinism": report.model_dump(mode="json")
        == evaluate(data).model_dump(mode="json"),
    }
    if not all(checks.values()):
        raise ValueError(
            f"Evaluator regression: {[k for k, v in checks.items() if not v]}"
        )
    return {
        "status": "PASS",
        "scope": "synthetic_evaluator_regression_only",
        "checks": checks,
        "known_bad_detected": 10,
        "counterfactual_pairs": 6,
        "trials": len(report.trials),
        "contract_hash": report.contract_hash,
        "dataset_hash": report.dataset_hash,
        "system_gate_status": report.gates["G1"].status,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("contract")
    commands.add_parser("self-test")
    run = commands.add_parser("evaluate")
    run.add_argument("input", type=Path)
    run.add_argument("--gate", choices=["G0", "G1", "G2", "G3"], default="G1")
    run.add_argument(
        "--output", type=Path, help="Create a new report; existing files are preserved"
    )
    args = parser.parse_args()
    code = 0
    try:
        if args.command == "contract":
            result = {
                "metrics": metric_contract(),
                "policy": POLICY,
                "contract_hash": contract_digest(),
                "input_schema": Dataset.model_json_schema(),
            }
        elif args.command == "self-test":
            result = _self_test()
        else:
            data = load_dataset(args.input.read_text(encoding="utf-8"))
            report = evaluate(data)
            result = report.model_dump(mode="json") | {
                "analysis_dataset_hash": analysis_hash(data),
                "dataset_snapshot": data.model_dump(mode="json"),
            }
            code = {"PASS": 0, "FAIL": 1, "INCONCLUSIVE": 2}[
                report.gates[args.gate].status
            ]
        serialized = canonical_json(result) + "\n"
        if args.command == "evaluate" and args.output is not None:
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(serialized)
        sys.stdout.write(serialized)
    except (OSError, ValueError, ValidationError) as exc:
        # Do not echo invalid payloads: they can contain private local material.
        sys.stderr.write(
            canonical_json({"status": "INVALID", "error_type": type(exc).__name__})
            + "\n"
        )
        return 3
    return code


if __name__ == "__main__":
    raise SystemExit(main())
