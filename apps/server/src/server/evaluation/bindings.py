"""Bind sealed synthetic-scenario captures to separately supplied semantics."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from ..ollama_types import ModelConfig
from .experiments import (
    ExperimentSuite,
    Receipt,
    _identity,
    _OfflineModel,
    _replay,
    load_suite,
)
from .models import (
    Action,
    Artifact,
    Case,
    Citation,
    Claim,
    Criterion,
    Dataset,
    DecisionOutput,
    Gold,
    QuestionJudgment,
    Record,
    Requirement,
    Support,
    Text,
    Trial,
    Versions,
    canonical_hash,
    canonical_json,
)
from .runtime_review import RuntimeExport, read_runtime_export


class AtomSpan(Record):
    field: Literal["observation", "unknowns", "reason"]
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    text: Text
    kind: Literal["claim", "non_claim"]
    rationale: Text
    criterion_id: str | None = None
    citation_id: str | None = None
    support: Support | None = None
    critical: bool | None = None
    evaluative: bool | None = None


class TrialBinding(Record):
    case_id: Text
    trial_index: int = Field(ge=1, le=3)
    export_sha256: str | None
    spans: list[AtomSpan] | None = None
    question: QuestionJudgment | None = None


class BindingSet(Record):
    schema_version: Literal["1.0.0"] = "1.0.0"
    run_hash: Text
    manifest_sha256: Text
    version: Text = "capture-binding-v1"
    rubric_version: Text = "runtime-binding-v1"
    annotator_id: Text | None = None
    annotation_origin: Literal["human", "synthetic"] | None = None
    case_gold: dict[str, Gold]
    trials: list[TrialBinding]


@dataclass(frozen=True)
class BindingPreparation:
    annotations: BindingSet
    context: dict[str, Any]
    facts: dict[str, Any]


@dataclass(frozen=True)
class _Trial:
    index: int
    receipt: Receipt
    export: RuntimeExport | None
    original_text: str | None


@dataclass(frozen=True)
class _Run:
    run_hash: str
    manifest_sha256: str
    manifest: dict[str, Any]
    report: dict[str, Any]
    suite: ExperimentSuite
    trials: list[_Trial]


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _json(text: str) -> Any:
    value = json.loads(text, object_pairs_hook=_pairs)
    canonical_json(value)
    return value


async def _load(folder: Path) -> _Run:
    if not (folder / "report.json").is_file():
        raise ValueError("A sealed capture report is required")
    manifest_bytes = (folder / "manifest.json").read_bytes()
    manifest = _json(manifest_bytes.decode("utf-8"))
    identity = manifest["identity"]
    suite = load_suite(canonical_json(identity["suite"]))
    if suite.source_origin != "synthetic" or any(
        case.scripted_answer_origin != "synthetic" for case in suite.cases
    ):
        raise ValueError("This binding contract requires synthetic source scenarios")
    config = ModelConfig.model_validate(identity["config"])
    names = {f"{i:04d}-{t}.json" for i in range(len(suite.cases)) for t in range(1, 4)}
    for child in ("intents", "outcomes", "receipts"):
        if {p.name for p in (folder / child).glob("*.json")} != names:
            raise ValueError("Sealed capture originals are incomplete or ambiguous")
    expected_identity = _identity(
        suite,
        config,
        _OfflineModel(identity["backend"]),
        identity["trial_timeout_seconds"],
        identity["model_identity"],
    )
    if (
        expected_identity != identity
        or canonical_hash(identity) != manifest["run_hash"]
    ):
        raise ValueError("Frozen source/configuration identity differs")
    # Sealed replay cannot reach publication, capture or reconciliation paths.
    report = _replay(suite, config, folder, manifest["run_hash"])
    trials = _materialize(folder, suite, report)
    return _Run(
        report["run_hash"], _sha(manifest_bytes), manifest, report, suite, trials
    )


def _materialize(
    folder: Path, suite: ExperimentSuite, report: dict[str, Any]
) -> list[_Trial]:
    trials = []
    exports = set()
    for i in range(len(suite.cases)):
        for t in range(1, 4):
            name = f"{i:04d}-{t}.json"
            raw = (folder / "receipts" / name).read_text(encoding="utf-8")
            receipt = Receipt.model_validate(_json(raw))
            digest = canonical_hash(
                receipt.model_dump(mode="json", exclude={"receipt_hash"})
            )
            if (
                digest != receipt.receipt_hash
                or digest != report["receipt_hashes"][len(trials)]
            ):
                raise ValueError("Receipt changed after sealed verification")
            if (
                _sha((folder / "outcomes" / name).read_bytes())
                != receipt.outcome_sha256
            ):
                raise ValueError("Outcome changed after sealed verification")
            text, data = None, None
            if receipt.export_sha256 is not None:
                exports.add(name)
                content = (folder / "exports" / name).read_bytes()
                if _sha(content) != receipt.export_sha256:
                    raise ValueError("Export changed after sealed verification")
                text = content.decode("utf-8")
                data = read_runtime_export(text, allow_empty=True)
            trials.append(_Trial(i, receipt, data, text))
    if {p.name for p in (folder / "exports").glob("*.json")} != exports:
        raise ValueError("Unexpected exports outside sealed receipts")
    return trials


def _artifact(ident: str, kind: str, text: str) -> Artifact:
    return Artifact.model_validate(
        dict(artifact_id=ident, kind=kind, text=text, sha256=_sha(text.encode()))
    )


def _citation(artifact: Artifact, quote: str) -> Citation:
    start = artifact.text.find(quote)
    if not quote.strip() or start < 0:
        raise ValueError("Captured source citation is unavailable")
    return Citation(
        artifact_id=artifact.artifact_id,
        start=start,
        end=start + len(quote),
        quote=quote,
    )


def _catalog(run: _Run) -> tuple[list[Artifact], list[Requirement], list[Criterion]]:
    frame = _artifact(
        "frame", "frame", canonical_json(run.suite.profile.model_dump(mode="json"))
    )
    artifacts, requirements, criteria = [frame], [], []
    if run.suite.job_description_text is not None:
        artifacts.append(
            _artifact("raw-jd", "job_description", run.suite.job_description_text)
        )
    for i, case in enumerate(run.suite.cases):
        artifacts.extend(
            [
                _artifact(f"resume:{i:04d}", "resume", case.materials_text),
                _artifact(f"answer:{i:04d}", "transcript", case.answer_text),
            ]
        )
    for competency in run.suite.profile.competencies:
        requirements.append(
            Requirement(
                requirement_id="practice:" + competency.id,
                text=competency.name,
                source_refs=[
                    _citation(frame, canonical_json(competency.model_dump(mode="json")))
                ],
            )
        )
        criteria.append(
            Criterion(
                criterion_id=competency.id,
                requirement_id="practice:" + competency.id,
                observable=" / ".join(competency.observable_signals),
                accepted_evidence=competency.observable_signals,
            )
        )
    return artifacts, requirements, criteria


def _decision(trial: _Trial) -> dict[str, Any] | None:
    data = trial.export
    if trial.receipt.status != "captured" or not trial.receipt.decision_recorded:
        return None
    if data is None or data.result is None or len(data.result.decisions) != 1:
        raise ValueError("Capture does not contain its single recorded decision")
    return data.result.decisions[0].model_dump(mode="json")


def _context(
    run: _Run, trial: _Trial, artifacts: dict[str, Artifact]
) -> dict[str, Any]:
    receipt, decision = trial.receipt, _decision(trial)
    citations: dict[str, Any] = {}
    if decision is not None:
        citations["observed"] = _citation(
            artifacts[f"answer:{trial.index:04d}"], decision["observed_quote"]
        ).model_dump(mode="json")
        for i, basis in enumerate(decision["bases"]):
            if basis["kind"] == "resume":
                citation = _citation(
                    artifacts[f"resume:{trial.index:04d}"], basis["ref"]
                )
            else:
                sources = (
                    run.suite.profile.evidence
                    if basis["kind"] == "jd"
                    else run.suite.profile.competencies
                )
                source = next(item for item in sources if item.id == basis["ref"])
                citation = _citation(
                    artifacts["frame"], canonical_json(source.model_dump(mode="json"))
                )
            citations[f"base:{i}"] = citation.model_dump(mode="json")
    return {
        "case_id": receipt.case_id,
        "trial_index": receipt.trial_index,
        "status": receipt.status,
        "export_sha256": receipt.export_sha256,
        "fields": {
            name: decision[name] for name in ("observation", "unknowns", "reason")
        }
        if decision
        else {},
        "runtime_action": decision["action"] if decision else None,
        "citations": citations,
        "question": trial.export.result.questions[-1].model_dump(mode="json")
        if decision
        and decision["action"] != "transition"
        and trial.export
        and trial.export.result
        else None,
    }


def _preparation(run: _Run) -> BindingPreparation:
    artifacts, requirements, criteria = _catalog(run)
    by_id = {a.artifact_id: a for a in artifacts}
    return BindingPreparation(
        BindingSet(
            run_hash=run.run_hash,
            manifest_sha256=run.manifest_sha256,
            case_gold={
                case.case_id: Gold(
                    ask_required=None,
                    allowed_actions=[],
                    prohibited_actions=[],
                    status="missing",
                    severity="major",
                )
                for case in run.suite.cases
            },
            trials=[
                TrialBinding(
                    case_id=t.receipt.case_id,
                    trial_index=t.receipt.trial_index,
                    export_sha256=t.receipt.export_sha256,
                )
                for t in run.trials
            ],
        ),
        {
            "run_hash": run.run_hash,
            "source_origin": run.suite.source_origin,
            "criteria_are_practice_frame": True,
            "artifacts": [a.model_dump(mode="json") for a in artifacts],
            "requirements": [r.model_dump(mode="json") for r in requirements],
            "criteria": [c.model_dump(mode="json") for c in criteria],
            "trials": [_context(run, t, by_id) for t in run.trials],
        },
        {
            "run_hash": run.run_hash,
            "trials_expected": len(run.trials),
            "status_counts": run.report["status_counts"],
            "pair_context_checks": run.report["pair_context_checks"],
            "formal_cf_expectations": 0,
            "human_validated_claim": False,
            "user_effect_claim": False,
        },
    )


async def prepare_bindings(folder: Path) -> BindingPreparation:
    """Read a sealed run offline; return sources and blank annotation inputs."""
    return _preparation(await _load(folder))


@dataclass(frozen=True)
class BindingResult:
    dataset: Dataset | None
    missing: list[str]
    facts: dict[str, Any]


_ACTIONS: dict[str, Action] = {
    "confirm": "clarify",
    "deepen": "deepen",
    "transition": "move_on",
}


def _check_identity(run: _Run, annotations: BindingSet) -> None:
    if (
        annotations.run_hash != run.run_hash
        or annotations.manifest_sha256 != run.manifest_sha256
    ):
        raise ValueError("Annotations refer to another capture")
    if set(annotations.case_gold) != {c.case_id for c in run.suite.cases}:
        raise ValueError("Gold declarations must retain every original case")
    expected = {(t.receipt.case_id, t.receipt.trial_index) for t in run.trials}
    actual = [(t.case_id, t.trial_index) for t in annotations.trials]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError("Annotation trials must match every original trial exactly")


def _check_spans(spans: list[AtomSpan], fields: dict[str, str]) -> None:
    for name, text in fields.items():
        cursor = 0
        for span in sorted(
            (s for s in spans if s.field == name), key=lambda s: s.start
        ):
            if span.start < cursor or span.end <= span.start or span.end > len(text):
                raise ValueError("Atom spans overlap or exceed captured text")
            if text[span.start : span.end] != span.text:
                raise ValueError("Atom quote differs from captured field")
            if text[cursor : span.start].strip():
                raise ValueError("Atomization leaves nonwhitespace text unclassified")
            cursor = span.end
        if text[cursor:].strip():
            raise ValueError("Atomization leaves a field incomplete")


def _nonclaim(span: AtomSpan) -> None:
    if any(
        value is not None
        for value in [
            span.criterion_id,
            span.citation_id,
            span.support,
            span.critical,
            span.evaluative,
        ]
    ):
        raise ValueError("Non-claim exclusions cannot contain claim labels")


def _claims(
    annotation: TrialBinding,
    context: dict[str, Any],
    criteria: set[str],
    missing: list[str],
) -> list[Claim]:
    prefix = f"{annotation.case_id}:{annotation.trial_index}"
    if annotation.spans is None:
        missing.append(prefix + ":atomization")
        return []
    _check_spans(annotation.spans, context["fields"])
    claims = []
    for span in annotation.spans:
        if span.kind == "non_claim":
            _nonclaim(span)
            continue
        if (
            span.criterion_id not in criteria
            or span.citation_id not in context["citations"]
        ):
            raise ValueError(
                "Claim mapping requires an available criterion and captured citation"
            )
        if span.critical is None or span.evaluative is None:
            missing.append(f"{prefix}:{span.field}:{span.start}:classification")
            continue
        claims.append(
            Claim(
                claim_id=f"{prefix}:{span.field}:{span.start}:{span.end}",
                criterion_id=span.criterion_id,
                text=span.text,
                citation=Citation.model_validate(
                    context["citations"][span.citation_id]
                ),
                support=span.support,
                critical=span.critical,
                evaluative=span.evaluative,
            )
        )
    if not claims and not any(item.startswith(prefix + ":") for item in missing):
        raise ValueError("The evaluation contract requires at least one explicit claim")
    return claims


def _trial_output(
    annotation: TrialBinding,
    context: dict[str, Any],
    criteria: set[str],
    missing: list[str],
) -> dict[str, Any] | None:
    if annotation.export_sha256 != context["export_sha256"]:
        raise ValueError("Annotation export hash differs from original")
    if context["runtime_action"] is None:
        if annotation.spans is not None or annotation.question is not None:
            raise ValueError(
                "A trial without an accepted decision cannot acquire annotations"
            )
        return None
    action = _ACTIONS[context["runtime_action"]]
    asks = action != "move_on"
    if not asks and annotation.question is not None:
        raise ValueError("Transition-without-followup has no question judgment")
    claims = _claims(annotation, context, criteria, missing)
    if not claims:
        return None
    return DecisionOutput(
        action=action,
        asked_followup=asks,
        target_criteria=list(dict.fromkeys(c.criterion_id for c in claims)),
        claims=claims,
        question=(annotation.question or QuestionJudgment()) if asks else None,
    ).model_dump(mode="json")


def _dataset(
    run: _Run,
    annotations: BindingSet,
    trials: list[Trial],
    artifacts: list[Artifact],
    requirements: list[Requirement],
    criteria: list[Criterion],
) -> Dataset:
    annotation_hash = canonical_hash(annotations.model_dump(mode="json"))
    identity = run.manifest["identity"]
    model = identity["model_identity"] or {}
    for trial in run.trials:
        if trial.original_text is not None:
            artifacts.append(
                _artifact(
                    f"runtime:{trial.index:04d}:{trial.receipt.trial_index}",
                    "model",
                    trial.original_text,
                )
            )
    artifacts.extend(
        [
            _artifact("capture-manifest", "other", canonical_json(run.manifest)),
            _artifact(
                "external-annotations",
                "judge",
                canonical_json(annotations.model_dump(mode="json")),
            ),
        ]
    )
    return Dataset(
        versions=Versions(
            contract_version="0.1.0",
            dataset_version=f"{annotations.version}:{annotation_hash}",
            gold_version="declared:" + annotation_hash
            if any(g.ready for g in annotations.case_gold.values())
            else "missing",
            rubric_version=annotations.rubric_version,
            prompt_version="capture:" + run.run_hash,
            model_version=model.get("digest")
            or "declared:" + identity["config"]["model"],
            suite_version=run.suite.suite_version,
            judge_version=annotations.annotator_id or "unassigned",
        ),
        provenance="synthetic",
        artifacts=artifacts,
        requirements=requirements,
        criteria=criteria,
        cases=[
            Case(
                case_id=case.case_id,
                input_artifact_ids=[
                    "frame",
                    *(["raw-jd"] if run.suite.job_description_text is not None else []),
                    f"resume:{i:04d}",
                    f"answer:{i:04d}",
                ],
                gold=annotations.case_gold[case.case_id],
            )
            for i, case in enumerate(run.suite.cases)
        ],
        trials=trials,
        pairs=[],
        calibration=[],
        reflections=[],
        participants=[],
        expected_participants=[],
        snapshots=[],
    )


async def bind_capture(folder: Path, annotations: BindingSet) -> BindingResult:
    """Validate explicit spans and mappings; never infer missing semantic labels."""
    # Freeze mutable caller inputs before the first await.
    annotations = annotations.model_copy(deep=True)
    run = await _load(folder)
    _check_identity(run, annotations)
    preparation = _preparation(run)
    artifacts, requirements, criteria = _catalog(run)
    by_key = {(a.case_id, a.trial_index): a for a in annotations.trials}
    criteria_ids = {c.criterion_id for c in criteria}
    missing = []
    if annotations.annotator_id is None:
        missing.append("annotator_id")
    if annotations.annotation_origin is None:
        missing.append("annotation_origin")
    trials = []
    for trial, context in zip(run.trials, preparation.context["trials"], strict=True):
        receipt = trial.receipt
        output = _trial_output(
            by_key[(receipt.case_id, receipt.trial_index)],
            context,
            criteria_ids,
            missing,
        )
        trials.append(
            Trial(
                case_id=receipt.case_id,
                trial_index=receipt.trial_index,
                raw_output=output,
            )
        )
    facts = dict(preparation.facts)
    facts.update(
        {
            "runtime_generation_failures": run.report["status_counts"].get(
                "generation_failed", 0
            ),
            "annotation_origin": annotations.annotation_origin,
            "annotation_origin_is_operator_declaration": True,
            "gold_cases_missing": sum(
                not g.ready for g in annotations.case_gold.values()
            ),
            "formal_cf_expectations_missing": len(run.suite.contrasts),
            "independent_gold_confirmed": False,
        }
    )
    data = (
        None
        if missing
        else _dataset(run, annotations, trials, artifacts, requirements, criteria)
    )
    return BindingResult(data, missing, facts)


def _write_new(destination: Path, contents: dict[str, Any]) -> None:
    destination.mkdir(parents=False, exist_ok=False, mode=0o700)
    for name, value in contents.items():
        path = destination / name
        with path.open("x", encoding="utf-8") as output:
            path.chmod(0o600)
            output.write(
                (value if isinstance(value, str) else canonical_json(value)) + "\n"
            )


async def _command(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    if args.destination.exists():
        raise FileExistsError("Destination already exists")
    if args.command == "prepare":
        prepared = await prepare_bindings(args.run)
        _write_new(
            args.destination,
            {
                "bindings.json": prepared.annotations.model_dump(mode="json"),
                "context.json": prepared.context,
                "schema.json": BindingSet.model_json_schema(),
                "facts.json": prepared.facts,
                "readme.md": (
                    "# 실제 출력의 의미 판정 연결\n\n"
                    "원문·행동·인용은 봉인된 실행 기록에서 가져옵니다. "
                    "bindings.json의 판정만 작성하세요. "
                    "각 원자는 observation/unknowns/reason의 "
                    "정확한 Unicode codepoint 범위와 인용 별칭을 사용합니다. "
                    "공백을 제외한 모든 문자를 분류하고, "
                    "non_claim 제외에는 이유를 적으세요. "
                    "criterion_id는 프로필의 연습 기준입니다. "
                    "critical/evaluative 분류는 명시해야 합니다. "
                    "support=null은 미판정, unknown은 입력된 의미 라벨입니다. "
                    "실제 판정자 ID와 human/synthetic 출처를 적으세요. "
                    "출처 선언은 인간 참여의 인증이 아닙니다. "
                    "실패한 trial을 성공한 의사결정으로 판정하지 않습니다. "
                    "CF 기대값·독립 gold·calibration은 자동 생성하지 않습니다. "
                    "누락된 원자화는 INCOMPLETE로 보고합니다."
                ),
            },
        )
        return {
            "status": "PREPARED",
            "trials": prepared.facts["trials_expected"],
            "run_hash": prepared.annotations.run_hash,
        }, 0
    text = args.annotations.read_text(encoding="utf-8")
    annotations = BindingSet.model_validate(_json(text))
    result = await bind_capture(args.run, annotations)
    report: dict[str, Any] = {
        "status": "INCOMPLETE" if result.dataset is None else "BOUND",
        "run_hash": annotations.run_hash,
        "annotations_sha256": canonical_hash(annotations.model_dump(mode="json")),
        "binding_module_sha256": _sha(Path(__file__).read_bytes()),
        "missing": result.missing,
        "facts": result.facts,
        "G1_status": "NOT_EVALUATED",
    }
    contents = {"binding-report.json": report}
    if result.dataset is not None:
        from .engine import evaluate

        evaluation = evaluate(result.dataset)
        contents["dataset.json"] = result.dataset.model_dump(mode="json")
        contents["legacy-evaluation-report.json"] = evaluation.model_dump(mode="json")
        report["G1_status"] = evaluation.gates["G1"].status
        report["dataset_hash"] = evaluation.dataset_hash
    _write_new(args.destination, contents)
    return report, 2 if result.dataset is None else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("run", type=Path)
    prepare.add_argument("destination", type=Path)
    bind = commands.add_parser("bind")
    bind.add_argument("run", type=Path)
    bind.add_argument("annotations", type=Path)
    bind.add_argument("destination", type=Path)
    try:
        result, code = asyncio.run(_command(parser.parse_args()))
        print(canonical_json(result))
        return code
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(
            canonical_json({"status": "INVALID", "error_type": type(exc).__name__}),
            file=sys.stderr,
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
