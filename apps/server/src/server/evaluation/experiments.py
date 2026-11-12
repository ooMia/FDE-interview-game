"""Repeat actual interview decisions, preserving every outcome without grading it."""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import math
import os
import platform
import sys
import time
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any, Literal, Self
from uuid import uuid4

from fde_profile import JobProfile
from fde_profile import models as profile_models
from pydantic import AwareDatetime, Field, model_validator

from .. import (
    experiment_response,
    interview_loop,
    interview_sessions,
    ollama_gateway,
    ollama_host,
    ollama_types,
)
from .. import settings as server_settings
from ..api import contracts as api_contracts
from ..api.contracts import AnswerSubmit, InterviewCreate, InterviewSnapshot
from ..interview_loop import InterviewModel
from ..interview_sessions import InterviewSessions
from ..ollama_types import ExperimentRequest, ExperimentResult, ModelConfig
from . import label as label_module
from . import models as evaluation_models
from . import runtime_review
from .label import session_lock
from .models import Record, Text, canonical_hash, canonical_json, unique
from .runtime_review import RuntimeExport, read_runtime_export


class ScriptCase(Record):
    case_id: Text
    materials_text: Text
    answer_text: Text
    scripted_answer_origin: Literal["synthetic", "human"]

    @model_validator(mode="after")
    def nonblank(self) -> Self:
        if not self.materials_text.strip() or not self.answer_text.strip():
            raise ValueError("Scripted materials and answer must be nonblank")
        return self


class Contrast(Record):
    pair_id: Text
    left: Text
    right: Text
    changed_field: Literal["answer_text"]


class ExperimentSuite(Record):
    schema_version: Literal["1.0.0"]
    suite_version: Text
    purpose: Literal["smoke", "mechanism_capture"]
    source_origin: Literal["synthetic", "provided_source"]
    profile: JobProfile
    opening_question: Text
    job_description_text: Text | None = None
    cases: list[ScriptCase] = Field(min_length=1)
    contrasts: list[Contrast] = Field(default_factory=list)

    @model_validator(mode="after")
    def fixed_comparisons(self) -> Self:
        if (
            self.job_description_text is not None
            and not self.job_description_text.strip()
        ):
            raise ValueError("Explicit raw JD must be nonblank")
        unique([c.case_id for c in self.cases], "case IDs")
        unique([p.pair_id for p in self.contrasts], "pair IDs")
        paired = [ident for p in self.contrasts for ident in [p.left, p.right]]
        unique(paired, "paired cases")
        cases = {c.case_id: c for c in self.cases}
        for pair in self.contrasts:
            if pair.left not in cases or pair.right not in cases:
                raise ValueError("Contrast refers to an unknown case")
            left, right = cases[pair.left], cases[pair.right]
            if (
                left.materials_text != right.materials_text
                or left.answer_text == right.answer_text
            ):
                raise ValueError("Contrasts must change only the answer")
            if left.scripted_answer_origin != right.scripted_answer_origin:
                raise ValueError("Contrast answer origins must match")
        if self.purpose == "mechanism_capture" and (
            len(self.contrasts) < 12 or len(self.cases) - len(paired) < 16
        ):
            raise ValueError(
                "Mechanism capture needs 12 contrasts and 16 general cases"
            )
        return self


Status = Literal[
    "captured",
    "generation_failed",
    "timeout",
    "cancelled",
    "runner_error",
    "missing_capture_metadata",
    "missing_response",
]


class Intent(Record):
    run_hash: Text
    case_id: Text
    trial_index: int = Field(ge=1, le=3)
    creation_id: Text
    started_at: AwareDatetime


class ProviderResponse(Record):
    method: Text
    path: Text
    status_code: int
    content_type: str | None
    body_base64: str
    body_sha256: Text
    text_utf8: str | None


class ProviderCall(Record):
    request_id: Text
    outcome: Literal["returned", "error", "cancelled"]
    responses: list[ProviderResponse]
    error_code: ollama_types.ErrorCode | None
    error_type: str | None


class Outcome(Record):
    schema_version: Literal["1.0.0"] = "1.0.0"
    run_hash: Text
    case_id: Text
    trial_index: int = Field(ge=1, le=3)
    status: Status
    intent_sha256: Text
    runtime_export: dict[str, Any] | None
    export_sha256: str | None
    provider_calls: list[ProviderCall] | None
    elapsed_seconds: float | None
    error_type: str | None
    recorded_at: Text


class Receipt(Record):
    schema_version: Literal["1.0.0"] = "1.0.0"
    run_hash: Text
    case_id: Text
    trial_index: int = Field(ge=1, le=3)
    status: Status
    export_sha256: str | None
    outcome_sha256: str
    reconciled: bool
    decision_recorded: bool
    opening_context_hash: str | None
    opening_matches_script: bool | None
    action: Literal["confirm", "deepen", "transition"] | None
    model_call_count: int = Field(ge=0)
    elapsed_seconds: float | None
    error_type: str | None
    recorded_at: Text
    receipt_hash: Text


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _read_json(text: str) -> Any:
    data = json.loads(text, object_pairs_hook=_unique)
    canonical_json(data)
    return data


def load_suite(text: str) -> ExperimentSuite:
    _read_json(text)
    return ExperimentSuite.model_validate_json(text)


def _bytes(data: object) -> bytes:
    return (canonical_json(data) + "\n").encode("utf-8")


def _publish(path: Path, data: object, *, replace: bool = False) -> None:
    temporary = path.parent / (".tmp-" + uuid4().hex)
    try:
        with os.fdopen(
            os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
        ) as handle:
            handle.write(_bytes(data))
            handle.flush()
            os.fsync(handle.fileno())
        if replace:
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _effective_config(suite: ExperimentSuite, config: ModelConfig) -> ModelConfig:
    style = (
        config.system_prompt
        + "\n실험의 첫 질문은 다음 문장 그대로 제시하세요. 근거와 의도도 기록하세요.\n"
        + suite.opening_question
    )
    return config.model_copy(deep=True, update={"system_prompt": style})


def _backend_identity(model: InterviewModel) -> dict[str, Any]:
    if isinstance(model, _OfflineModel):
        return deepcopy(model.backend)
    result: dict[str, Any] = {
        "type": f"{type(model).__module__}.{type(model).__qualname__}",
        "gateway_settings": None,
        "transport_type": None,
    }
    if isinstance(model, ollama_gateway.OllamaGateway):
        names = {
            "ollama_hostname",
            "ollama_ipv4_network",
            "ollama_port",
            "ollama_scheme",
            "ollama_discovery_timeout_seconds",
            "ollama_http_timeout_seconds",
            "ollama_generation_timeout_seconds",
            "ollama_probe_model",
            "ollama_keep_alive",
        }
        result["gateway_settings"] = model.settings.model_dump(
            mode="json", include=names
        )
        if model.transport is not None:
            result["transport_type"] = (
                f"{type(model.transport).__module__}.{type(model.transport).__qualname__}"
            )
    return result


def _identity(
    suite: ExperimentSuite,
    config: ModelConfig,
    model: InterviewModel,
    timeout: float,
    model_identity: dict[str, Any] | None,
) -> dict[str, Any]:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Trial timeout must be finite and positive")
    sources = {
        "experiments": __file__,
        "interview_loop": interview_loop.__file__,
        "interview_sessions": interview_sessions.__file__,
        "ollama_gateway": ollama_gateway.__file__,
        "runtime_review": runtime_review.__file__,
        "experiment_response": experiment_response.__file__,
        "ollama_types": ollama_types.__file__,
        "ollama_host": ollama_host.__file__,
        "settings": server_settings.__file__,
        "api_contracts": api_contracts.__file__,
        "evaluation_models": evaluation_models.__file__,
        "label_lock": label_module.__file__,
        "profile_models": profile_models.__file__,
    }
    return {
        "runner_version": "runtime-capture-v1",
        "suite": suite.model_dump(mode="json"),
        "config": config.model_dump(mode="json"),
        "effective_config": _effective_config(suite, config).model_dump(mode="json"),
        "repeats": 3,
        "trial_timeout_seconds": float(timeout),
        "model_identity": deepcopy(model_identity),
        "backend": _backend_identity(model),
        "source_hashes": {
            name: hashlib.sha256(Path(path).read_bytes()).hexdigest()
            for name, path in sources.items()
        },
        "dependencies": {
            name: version(name)
            for name in ["httpx", "ollama", "pydantic", "jsonschema", "zeroconf"]
        },
        "python_version": platform.python_version(),
        "system_prompt_sha256": hashlib.sha256(
            interview_loop._SYSTEM.encode()
        ).hexdigest(),
        "private_response_capture": (
            "decoded HTTP body before status/JSON/schema validation; "
            "may include thinking"
        ),
    }


def _body(
    suite: ExperimentSuite,
    config: ModelConfig,
    run_hash: str,
    case: ScriptCase,
    index: int,
    trial: int,
) -> InterviewCreate:
    return InterviewCreate(
        profile_id=suite.profile.profile_id,
        materials_text=case.materials_text,
        config=_effective_config(suite, config),
        max_regular=1,
        max_followups=2,
        creation_id=f"experiment-{run_hash[:16]}-{index}-{trial}",
    )


async def _settled(manager: InterviewSessions, ident: str) -> InterviewSnapshot:
    while True:
        snapshot = manager.get(ident)
        if snapshot.status != "generating":
            return snapshot
        await asyncio.sleep(0.01)


class _ObservedModel:
    def __init__(self, model: InterviewModel) -> None:
        self.model = model
        self.calls: list[dict[str, Any]] = []

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        record: dict[str, Any] = {
            "request_id": body.request_id,
            "outcome": "pending",
            "responses": [],
            "error_code": None,
            "error_type": None,
        }
        self.calls.append(record)

        def received(response: ollama_gateway.ReceivedResponse) -> None:
            try:
                text = response.body.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            record["responses"].append(
                {
                    "method": response.method,
                    "path": response.path,
                    "status_code": response.status_code,
                    "content_type": response.content_type,
                    "body_base64": base64.b64encode(response.body).decode("ascii"),
                    "body_sha256": hashlib.sha256(response.body).hexdigest(),
                    "text_utf8": text,
                }
            )

        try:
            with ollama_gateway.observe_responses(received):
                value = await self.model.chat(body)
            record["outcome"] = "returned"
            return value
        except asyncio.CancelledError:
            record["outcome"] = "cancelled"
            raise
        except Exception as exc:
            record["outcome"] = "error"
            record["error_type"] = type(exc).__name__
            if isinstance(exc, ollama_gateway.OllamaCallError):
                record["error_code"] = exc.code
            raise


async def _capture(
    suite: ExperimentSuite,
    case: ScriptCase,
    body: InterviewCreate,
    model: InterviewModel,
    timeout: float,
) -> tuple[Status, dict[str, Any], str | None, bool, list[dict[str, Any]]]:
    manager = InterviewSessions()
    observed = _ObservedModel(model)
    created = manager.create(suite.profile, body, observed)
    status: Status = "generation_failed"
    error_type, cancelled = None, False
    try:
        async with asyncio.timeout(timeout):
            opening = await _settled(manager, created.interview_id)
            if opening.status == "ready" and opening.current_question is not None:
                manager.submit(
                    created.interview_id,
                    AnswerSubmit(
                        submission_id="scripted-answer",
                        question_id=opening.current_question.question_id,
                        text=case.answer_text,
                        input_mode="manual",
                    ),
                )
                await _settled(manager, created.interview_id)
                manager.interrupt(created.interview_id)
                if len(manager.result(created.interview_id).decisions) == 1:
                    status = "captured"
    except TimeoutError:
        status = "timeout"
    except asyncio.CancelledError:
        status, cancelled = "cancelled", True
    except Exception as exc:
        status, error_type = "runner_error", type(exc).__name__
    finally:
        manager.interrupt(created.interview_id)
        await manager.close()
    return (
        status,
        manager.export(created.interview_id),
        error_type,
        cancelled,
        observed.calls,
    )


def _check_runtime(
    data: dict[str, Any],
    body: InterviewCreate,
    suite: ExperimentSuite,
    case: ScriptCase,
) -> RuntimeExport:
    captured = read_runtime_export(canonical_json(data), allow_empty=True)
    if captured.profile != suite.profile or captured.configuration != body:
        raise ValueError("Runtime differs from the frozen profile/configuration")
    answers = captured.snapshot.submitted_answers
    if len(answers) > 1 or any(
        a.text != case.answer_text
        or a.submission_id != "scripted-answer"
        or a.input_mode != "manual"
        for a in answers
    ):
        raise ValueError("Confirmed answer differs from frozen script")
    return captured


def _check_provider_calls(
    calls: list[ProviderCall] | None, data: RuntimeExport | None
) -> None:
    if calls is None:
        return
    ids = (
        [record["request"]["request_id"] for record in data.model_calls] if data else []
    )
    if [record.request_id for record in calls] != ids:
        raise ValueError("Provider calls differ from runtime requests")
    for call in calls:
        for response in call.responses:
            raw = base64.b64decode(response.body_base64, validate=True)
            if hashlib.sha256(raw).hexdigest() != response.body_sha256:
                raise ValueError("Provider response original was changed")
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            if response.text_utf8 != text:
                raise ValueError("Provider response view differs from original bytes")


def _check_outcome(
    path: Path,
    intent: Path,
    body: InterviewCreate,
    suite: ExperimentSuite,
    case: ScriptCase,
    trial: int,
    run_hash: str,
) -> Outcome:
    text = path.read_text(encoding="utf-8")
    _read_json(text)
    outcome = Outcome.model_validate_json(text)
    _check_intent(intent, body, case, trial, run_hash)
    if (outcome.run_hash, outcome.case_id, outcome.trial_index) != (
        run_hash,
        case.case_id,
        trial,
    ):
        raise ValueError("Outcome belongs to another trial")
    if hashlib.sha256(intent.read_bytes()).hexdigest() != outcome.intent_sha256:
        raise ValueError("Original intent was changed")
    data = None
    expected = None
    if outcome.runtime_export is not None:
        data = _check_runtime(outcome.runtime_export, body, suite, case)
        expected = hashlib.sha256(_bytes(outcome.runtime_export)).hexdigest()
    if expected != outcome.export_sha256:
        raise ValueError("Outcome original hash mismatch")
    _check_provider_calls(outcome.provider_calls, data)
    return outcome


def _observations(data: RuntimeExport | None, suite: ExperimentSuite) -> dict[str, Any]:
    first = data.snapshot.questions[0] if data and data.snapshot.questions else None
    decisions = data.result.decisions if data and data.result else []
    return {
        "decision_recorded": len(decisions) == 1,
        "opening_context_hash": canonical_hash(first.model_dump(mode="json"))
        if first
        else None,
        "opening_matches_script": first.text == suite.opening_question
        if first
        else None,
        "action": decisions[0].action if len(decisions) == 1 else None,
        "model_call_count": len(data.model_calls) if data else 0,
    }


def _receipt(
    case: ScriptCase,
    trial: int,
    run_hash: str,
    suite: ExperimentSuite,
    export: Path,
    body: InterviewCreate,
    original: Path,
    intent: Path,
    *,
    reconciled: bool,
) -> Receipt:
    outcome = _check_outcome(original, intent, body, suite, case, trial, run_hash)
    if outcome.runtime_export is not None:
        if (
            not export.exists()
            or hashlib.sha256(export.read_bytes()).hexdigest() != outcome.export_sha256
        ):
            raise ValueError("Export view differs from atomic original")
        data = _check_runtime(outcome.runtime_export, body, suite, case)
    else:
        if export.exists():
            raise ValueError("Missing original conflicts with export")
        data = None
    payload = {
        "schema_version": "1.0.0",
        "run_hash": run_hash,
        "case_id": case.case_id,
        "trial_index": trial,
        "status": outcome.status,
        "export_sha256": outcome.export_sha256,
        "outcome_sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
        **_observations(data, suite),
        "elapsed_seconds": outcome.elapsed_seconds,
        "error_type": outcome.error_type,
        "recorded_at": outcome.recorded_at,
        "reconciled": reconciled,
    }
    return Receipt.model_validate(payload | {"receipt_hash": canonical_hash(payload)})


def _verify_receipt(
    path: Path,
    export: Path,
    body: InterviewCreate,
    case: ScriptCase,
    trial: int,
    run_hash: str,
    suite: ExperimentSuite,
    original: Path,
    intent: Path,
) -> Receipt:
    text = path.read_text(encoding="utf-8")
    _read_json(text)
    receipt = Receipt.model_validate_json(text)
    if receipt.receipt_hash != canonical_hash(
        receipt.model_dump(mode="json", exclude={"receipt_hash"})
    ):
        raise ValueError("Receipt was changed")
    expected = _receipt(
        case,
        trial,
        run_hash,
        suite,
        export,
        body,
        original,
        intent,
        reconciled=receipt.reconciled,
    )
    if receipt != expected:
        raise ValueError("Receipt differs from original capture outcome")
    return receipt


def _paths(folder: Path, index: int, trial: int) -> tuple[Path, Path, Path, Path]:
    name = f"{index:04d}-{trial}.json"
    return (
        folder / "intents" / name,
        folder / "outcomes" / name,
        folder / "exports" / name,
        folder / "receipts" / name,
    )


def _summary(
    suite: ExperimentSuite, run_hash: str, receipts: list[Receipt]
) -> dict[str, Any]:
    by_key = {(r.case_id, r.trial_index): r for r in receipts}
    comparisons = []
    for pair in suite.contrasts:
        for trial in range(1, 4):
            left, right = by_key[(pair.left, trial)], by_key[(pair.right, trial)]
            comparable = None
            if (
                left.opening_context_hash is not None
                and right.opening_context_hash is not None
            ):
                comparable = (
                    left.opening_context_hash == right.opening_context_hash
                    and bool(
                        left.opening_matches_script and right.opening_matches_script
                    )
                )
            comparisons.append(
                {
                    "pair_id": pair.pair_id,
                    "trial_index": trial,
                    "comparable": comparable,
                    "left_action": left.action,
                    "right_action": right.action,
                }
            )
    return {
        "schema_version": "1.0.0",
        "run_hash": run_hash,
        "suite_version": suite.suite_version,
        "purpose": suite.purpose,
        "source_origin": suite.source_origin,
        "origin_is_operator_declaration": True,
        "scripted_answer_origins": dict(
            Counter(c.scripted_answer_origin for c in suite.cases)
        ),
        "trials_expected": len(suite.cases) * 3,
        "receipts_recorded": len(receipts),
        "decision_captures": sum(r.decision_recorded for r in receipts),
        "status_counts": dict(Counter(r.status for r in receipts)),
        "reconciled_receipts": sum(r.reconciled for r in receipts),
        "pair_context_checks": comparisons,
        "evaluation_status": "ungraded",
        "G1_status": "NOT_EVALUATED",
        "human_validated_claim": False,
        "user_effect_claim": False,
        "receipt_hashes": [r.receipt_hash for r in receipts],
        "missing_inputs": [
            *(
                []
                if suite.job_description_text is not None
                else ["raw_job_description"]
            ),
            "semantic_atomization_and_judgments",
            "criterion_mapping",
            "independent_gold",
        ],
        "known_bad_reference": (
            "Separate evaluator oracle probes; not included in interviewer captures"
        ),
    }


def _manifest(folder: Path, identity: dict[str, Any], resume: bool) -> str:
    run_hash = canonical_hash(identity)
    if folder.exists():
        if not resume:
            raise FileExistsError("Experiment destination already exists")
        manifest = _read_json((folder / "manifest.json").read_text(encoding="utf-8"))
        if manifest["identity"] != identity or manifest["run_hash"] != run_hash:
            raise ValueError(
                "Changed suite/config/source/model requires a new experiment"
            )
    else:
        folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    return run_hash


def _replay(
    suite: ExperimentSuite, config: ModelConfig, folder: Path, run_hash: str
) -> dict[str, Any]:
    receipts = []
    for index, case in enumerate(suite.cases):
        for trial in range(1, 4):
            intent, original, export, receipt = _paths(folder, index, trial)
            receipts.append(
                _verify_receipt(
                    receipt,
                    export,
                    _body(suite, config, run_hash, case, index, trial),
                    case,
                    trial,
                    run_hash,
                    suite,
                    original,
                    intent,
                )
            )
    report = _summary(suite, run_hash, receipts)
    if _read_json((folder / "report.json").read_text(encoding="utf-8")) != report:
        raise ValueError("Sealed report differs from original receipts")
    return report


def _check_intent(
    path: Path, body: InterviewCreate, case: ScriptCase, trial: int, run_hash: str
) -> None:
    text = path.read_text(encoding="utf-8")
    _read_json(text)
    intent = Intent.model_validate_json(text)
    if (intent.run_hash, intent.case_id, intent.trial_index, intent.creation_id) != (
        run_hash,
        case.case_id,
        trial,
        body.creation_id,
    ):
        raise ValueError("Intent belongs to another trial")


def _outcome(
    case: ScriptCase,
    trial: int,
    run_hash: str,
    intent: Path,
    status: Status,
    data: dict[str, Any] | None,
    provider_calls: list[dict[str, Any]] | None,
    elapsed: float | None,
    error: str | None,
) -> Outcome:
    return Outcome(
        run_hash=run_hash,
        case_id=case.case_id,
        trial_index=trial,
        status=status,
        intent_sha256=hashlib.sha256(intent.read_bytes()).hexdigest(),
        runtime_export=data,
        export_sha256=hashlib.sha256(_bytes(data)).hexdigest()
        if data is not None
        else None,
        provider_calls=[ProviderCall.model_validate(call) for call in provider_calls]
        if provider_calls is not None
        else None,
        elapsed_seconds=elapsed,
        error_type=error,
        recorded_at=datetime.now(UTC).isoformat(),
    )


async def _trial(
    suite: ExperimentSuite,
    config: ModelConfig,
    model: InterviewModel,
    folder: Path,
    run_hash: str,
    case: ScriptCase,
    index: int,
    trial: int,
    timeout: float,
) -> Receipt:
    intent, original, export, receipt = _paths(folder, index, trial)
    body = _body(suite, config, run_hash, case, index, trial)
    if receipt.exists():
        return _verify_receipt(
            receipt, export, body, case, trial, run_hash, suite, original, intent
        )
    reconciled, cancelled = False, False
    if original.exists():
        outcome = _check_outcome(original, intent, body, suite, case, trial, run_hash)
        reconciled = True
    elif intent.exists():
        _check_intent(intent, body, case, trial, run_hash)
        data = (
            _read_json(export.read_text(encoding="utf-8")) if export.exists() else None
        )
        status: Status = (
            "missing_capture_metadata" if data is not None else "missing_response"
        )
        outcome = _outcome(
            case,
            trial,
            run_hash,
            intent,
            status,
            data,
            None,
            None,
            "original_outcome_unavailable",
        )
        _publish(original, outcome.model_dump(mode="json"))
        reconciled = True
    else:
        if export.exists():
            raise ValueError("Export has no original intent")
        _publish(
            intent,
            {
                "run_hash": run_hash,
                "case_id": case.case_id,
                "trial_index": trial,
                "creation_id": body.creation_id,
                "started_at": datetime.now(UTC).isoformat(),
            },
        )
        start = time.monotonic()
        status, data, error, cancelled, provider_calls = await _capture(
            suite, case, body, model, timeout
        )
        outcome = _outcome(
            case,
            trial,
            run_hash,
            intent,
            status,
            data,
            provider_calls,
            round(time.monotonic() - start, 6),
            error,
        )
        # One atomic original preserves outcome, bytes and timing before derived views.
        _publish(original, outcome.model_dump(mode="json"))
    if outcome.runtime_export is not None and not export.exists():
        _publish(export, outcome.runtime_export)
    record = _receipt(
        case,
        trial,
        run_hash,
        suite,
        export,
        body,
        original,
        intent,
        reconciled=reconciled,
    )
    _publish(receipt, record.model_dump(mode="json"))
    if cancelled:
        raise asyncio.CancelledError
    return record


async def run_experiment(
    suite: ExperimentSuite,
    config: ModelConfig,
    model: InterviewModel,
    destination: Path,
    *,
    resume: bool = False,
    timeout_seconds: float = 1500,
    model_identity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    suite, config = suite.model_copy(deep=True), config.model_copy(deep=True)
    identity = _identity(suite, config, model, timeout_seconds, model_identity)
    run_hash = _manifest(destination, identity, resume)
    with session_lock(destination):
        if not (destination / "manifest.json").exists():
            _publish(
                destination / "manifest.json",
                {
                    "run_hash": run_hash,
                    "identity": identity,
                    "created_at": datetime.now(UTC).isoformat(),
                },
            )
            for name in ["intents", "outcomes", "exports", "receipts"]:
                (destination / name).mkdir()
        if (destination / "report.json").exists():
            return _replay(suite, config, destination, run_hash)
        receipts = []
        for index, case in enumerate(suite.cases):
            for trial in range(1, 4):
                _publish(
                    destination / "progress.json",
                    {
                        "run_hash": run_hash,
                        "status": "running",
                        "recorded": len(receipts),
                        "expected": len(suite.cases) * 3,
                        "active_case_index": index,
                        "active_trial": trial,
                    },
                    replace=True,
                )
                record = await _trial(
                    suite,
                    config,
                    model,
                    destination,
                    run_hash,
                    case,
                    index,
                    trial,
                    timeout_seconds,
                )
                receipts.append(record)
        report = _summary(suite, run_hash, receipts)
        _publish(destination / "report.json", report)
        _publish(
            destination / "progress.json",
            {
                "run_hash": run_hash,
                "status": "capture_complete_ungraded",
                "recorded": len(receipts),
                "expected": len(suite.cases) * 3,
            },
            replace=True,
        )
        return report


class _OfflineModel:
    def __init__(self, backend: dict[str, Any]) -> None:
        self.backend = backend

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        raise RuntimeError("Offline replay cannot generate model responses")


def _needs_generation(suite: ExperimentSuite, folder: Path) -> bool:
    return any(
        not any(path.exists() for path in _paths(folder, index, trial))
        for index in range(len(suite.cases))
        for trial in range(1, 4)
    )


async def _main_run(args: argparse.Namespace) -> dict[str, Any]:
    suite = load_suite(args.suite.read_text(encoding="utf-8"))
    text = args.config.read_text(encoding="utf-8")
    _read_json(text)
    config = ModelConfig.model_validate_json(text)
    if (
        args.resume
        and (args.destination / "manifest.json").exists()
        and not _needs_generation(suite, args.destination)
    ):
        previous = _read_json(
            (args.destination / "manifest.json").read_text(encoding="utf-8")
        )
        return await run_experiment(
            suite,
            config,
            _OfflineModel(previous["identity"]["backend"]),
            args.destination,
            resume=True,
            timeout_seconds=args.trial_timeout_seconds,
            model_identity=previous["identity"]["model_identity"],
        )
    gateway = ollama_gateway.get_ollama_gateway()
    installed = await gateway.list_models()
    selected = next(
        (entry for entry in installed.models if entry.model == config.model), None
    )
    if selected is None:
        raise ValueError("Choose an already installed model")
    identity = {
        key: value
        for key, value in selected.model_dump(mode="json").items()
        if key != "modified_at"
    }
    return await run_experiment(
        suite,
        config,
        gateway,
        args.destination,
        resume=args.resume,
        timeout_seconds=args.trial_timeout_seconds,
        model_identity=identity,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--trial-timeout-seconds", type=float, default=1500)
    args = parser.parse_args()
    try:
        report = asyncio.run(_main_run(args))
        print(canonical_json(report))
        if any(
            report["status_counts"].get(status)
            for status in ("missing_response", "missing_capture_metadata", "cancelled")
        ):
            return 2
        successful = report["decision_captures"] == report["trials_expected"]
        successful = successful and not (set(report["status_counts"]) - {"captured"})
        return 0 if successful else 1
    except (KeyboardInterrupt, asyncio.CancelledError):
        print(
            canonical_json({"status": "INTERRUPTED", "evaluation_status": "ungraded"}),
            file=sys.stderr,
        )
        return 2
    except ollama_gateway.OllamaCallError as exc:
        print(
            canonical_json({"status": "UNAVAILABLE", "code": exc.code}), file=sys.stderr
        )
        return 3
    except (OSError, ValueError, KeyError) as exc:
        print(
            canonical_json({"status": "INVALID", "error_type": type(exc).__name__}),
            file=sys.stderr,
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
