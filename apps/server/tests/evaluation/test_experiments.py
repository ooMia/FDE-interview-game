"""Repeated model collection uses actual runtime, with immutable resumable records."""

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from test_interview_sessions import Model, profile

from server.ollama_types import ModelConfig

pytestmark = pytest.mark.integration


def suite_data() -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "suite_version": "capture-smoke-v1",
        "purpose": "smoke",
        "source_origin": "synthetic",
        "profile": profile().model_dump(mode="json"),
        "opening_question": "통합 방식을 선택한 이유를 설명해 주세요.",
        "cases": [
            {
                "case_id": "ambiguous",
                "materials_text": "합성 통합 경험",
                "answer_text": "  비용을 비교했습니다.\n",
                "scripted_answer_origin": "synthetic",
            },
            {
                "case_id": "specific",
                "materials_text": "합성 통합 경험",
                "answer_text": "지연 200ms와 월 비용 30만 원을 비교했습니다.",
                "scripted_answer_origin": "synthetic",
            },
        ],
        "contrasts": [
            {
                "pair_id": "CF-live-01",
                "left": "ambiguous",
                "right": "specific",
                "changed_field": "answer_text",
            }
        ],
    }


def suite() -> Any:
    from server.evaluation.experiments import load_suite

    return load_suite(json.dumps(suite_data(), ensure_ascii=False))


def test_capture_preserves_all_three_trials_and_never_creates_grades(
    tmp_path: Path,
) -> None:
    from server.evaluation.experiments import run_experiment

    folder = tmp_path / "run"
    report = asyncio.run(
        run_experiment(suite(), ModelConfig(model="synthetic"), Model(), folder)
    )
    assert report["trials_expected"] == 6 and report["decision_captures"] == 6
    assert (
        report["evaluation_status"] == "ungraded"
        and report["G1_status"] == "NOT_EVALUATED"
    )
    assert (
        report["human_validated_claim"] is False
        and report["user_effect_claim"] is False
    )
    assert len(report["pair_context_checks"]) == 3
    assert all(pair["comparable"] is True for pair in report["pair_context_checks"])
    exports = sorted((folder / "exports").glob("*.json"))
    assert len(exports) == 6
    first = json.loads(exports[0].read_text())
    assert (
        first["snapshot"]["submitted_answers"][0]["text"] == "  비용을 비교했습니다.\n"
    )
    assert first["model_calls"] and first["result"]["decisions"]
    assert first["result"]["reflections"] == []
    manifest = json.loads((folder / "manifest.json").read_text())
    assert (
        manifest["identity"]["suite"]["cases"][0]["scripted_answer_origin"]
        == "synthetic"
    )


def test_sealed_run_replays_without_more_generation_or_overwrite(
    tmp_path: Path,
) -> None:
    from server.evaluation.experiments import run_experiment

    folder, model = tmp_path / "run", Model()
    config = ModelConfig(model="synthetic")
    first = asyncio.run(run_experiment(suite(), config, model, folder))
    requests = len(model.requests)
    original = (folder / "report.json").read_bytes()
    replay = asyncio.run(run_experiment(suite(), config, model, folder, resume=True))
    assert replay == first and (folder / "report.json").read_bytes() == original
    assert len(model.requests) == requests
    with pytest.raises(ValueError):
        asyncio.run(
            run_experiment(
                suite(),
                config.model_copy(update={"model": "changed"}),
                model,
                folder,
                resume=True,
            )
        )
    with pytest.raises(FileExistsError):
        asyncio.run(run_experiment(suite(), config, model, folder))


@pytest.mark.parametrize("target", ["exports", "receipts"])
def test_sealed_run_rejects_corrupt_originals(tmp_path: Path, target: str) -> None:
    from server.evaluation.experiments import run_experiment

    folder, config = tmp_path / "run", ModelConfig(model="synthetic")
    asyncio.run(run_experiment(suite(), config, Model(), folder))
    path = min((folder / target).glob("*.json"))
    path.write_text("{}")
    with pytest.raises(ValueError):
        asyncio.run(run_experiment(suite(), config, Model(), folder, resume=True))


def test_missing_receipt_can_be_reconciled_without_regeneration(tmp_path: Path) -> None:
    from server.evaluation.experiments import run_experiment

    folder, config, model = tmp_path / "run", ModelConfig(model="synthetic"), Model()
    asyncio.run(run_experiment(suite(), config, model, folder))
    calls = len(model.requests)
    (folder / "report.json").unlink()
    min((folder / "receipts").glob("*.json")).unlink()
    result = asyncio.run(run_experiment(suite(), config, model, folder, resume=True))
    assert result["decision_captures"] == 6
    assert result["status_counts"] == {"captured": 6}
    assert result["reconciled_receipts"] == 1
    assert len(model.requests) == calls


def test_orphan_intent_remains_missing_in_denominator_without_hidden_retry(
    tmp_path: Path,
) -> None:
    from server.evaluation.experiments import run_experiment

    folder, config, model = tmp_path / "run", ModelConfig(model="synthetic"), Model()
    asyncio.run(run_experiment(suite(), config, model, folder))
    calls = len(model.requests)
    (folder / "report.json").unlink()
    min((folder / "receipts").glob("*.json")).unlink()
    min((folder / "exports").glob("*.json")).unlink()
    min((folder / "outcomes").glob("*.json")).unlink()
    result = asyncio.run(run_experiment(suite(), config, model, folder, resume=True))
    assert result["trials_expected"] == 6 and result["decision_captures"] == 5
    assert result["status_counts"]["missing_response"] == 1
    assert len(model.requests) == calls


def test_timeout_is_recorded_for_each_trial_with_terminal_exports(
    tmp_path: Path,
) -> None:
    from server.evaluation.experiments import load_suite, run_experiment

    data = suite_data()
    data["cases"] = data["cases"][:1]
    data["contrasts"] = []

    async def scenario() -> dict[str, Any]:
        model = Model()
        model.gate = asyncio.Event()
        return await run_experiment(
            load_suite(json.dumps(data)),
            ModelConfig(model="synthetic"),
            model,
            tmp_path / "run",
            timeout_seconds=0.02,
        )

    result = asyncio.run(scenario())
    assert result["trials_expected"] == 3 and result["decision_captures"] == 0
    assert result["status_counts"] == {"timeout": 3}
    assert all(
        json.loads(p.read_text())["snapshot"]["status"] == "interrupted"
        for p in (tmp_path / "run/exports").glob("*.json")
    )


def test_same_run_cannot_execute_concurrently(tmp_path: Path) -> None:
    from server.evaluation.experiments import run_experiment

    async def scenario() -> None:
        model, folder, config = (
            Model(),
            tmp_path / "run",
            ModelConfig(model="synthetic"),
        )
        model.gate = asyncio.Event()
        running = asyncio.create_task(run_experiment(suite(), config, model, folder))
        for _ in range(100):
            if model.requests:
                break
            await asyncio.sleep(0.01)
        with pytest.raises(ValueError):
            await run_experiment(suite(), config, Model(), folder, resume=True)
        model.gate.set()
        assert (await running)["decision_captures"] == 6

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "mutation",
    [
        "different_resume",
        "same_answer",
        "missing_case",
        "duplicate_case",
        "small_mechanism",
    ],
)
def test_invalid_or_confounding_suite_is_rejected(mutation: str) -> None:
    from server.evaluation.experiments import load_suite

    data = suite_data()
    if mutation == "different_resume":
        data["cases"][1]["materials_text"] = "different source"
    elif mutation == "same_answer":
        data["cases"][1]["answer_text"] = data["cases"][0]["answer_text"]
    elif mutation == "missing_case":
        data["contrasts"][0]["right"] = "absent"
    elif mutation == "duplicate_case":
        data["cases"][1]["case_id"] = data["cases"][0]["case_id"]
    else:
        data["purpose"] = "mechanism_capture"
    with pytest.raises(ValueError):
        load_suite(json.dumps(data))


def test_accepted_followup_is_recorded_before_intentional_stop(tmp_path: Path) -> None:
    from copy import deepcopy

    from server.evaluation.experiments import load_suite, run_experiment
    from server.ollama_types import ExperimentRequest, ExperimentResult

    class FollowupModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            response = await super().chat(body)
            task = json.loads(body.request.messages[-1].content)["task"]
            if task["operation"] == "observe_and_decide":
                value = deepcopy(response.value)
                assert isinstance(value, dict)
                value["action"] = "deepen"
                value["next_question"] = {
                    "text": "그 비용의 범위를 설명해 주세요.",
                    "intent": "근거 심화",
                    "bases": [{"kind": "jd", "ref": "E01"}],
                }
                content = json.dumps(value, ensure_ascii=False)
                return ExperimentResult(
                    request_id=body.request_id,
                    value=value,
                    content=content,
                    raw_response={"message": {"content": content}},
                )
            return response

    data = suite_data()
    data["cases"] = data["cases"][:1]
    data["contrasts"] = []
    result = asyncio.run(
        run_experiment(
            load_suite(json.dumps(data)),
            ModelConfig(model="synthetic"),
            FollowupModel(),
            tmp_path / "run",
        )
    )
    assert result["status_counts"] == {"captured": 3}
    assert result["decision_captures"] == 3
    exports = list((tmp_path / "run/exports").glob("*.json"))
    assert all(
        len(json.loads(p.read_text())["snapshot"]["questions"]) == 2 for p in exports
    )
    assert all(
        json.loads(p.read_text())["snapshot"]["status"] == "interrupted"
        for p in exports
    )


def test_sealed_cli_replay_does_not_require_live_ollama_or_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess
    import sys

    from server.evaluation.experiments import run_experiment

    config = ModelConfig(model="synthetic")
    suite_file, config_file, folder = (
        tmp_path / "suite.json",
        tmp_path / "config.json",
        tmp_path / "run",
    )
    suite_file.write_text(json.dumps(suite_data()))
    config_file.write_text(config.model_dump_json())
    asyncio.run(run_experiment(suite(), config, Model(), folder))
    monkeypatch.setenv("FDE_OLLAMA_PORT", "not-an-integer")
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "server.evaluation.experiments",
            str(suite_file),
            str(config_file),
            str(folder),
            "--resume",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["decision_captures"] == 6


def test_cancellation_keeps_original_and_resume_does_not_repeat_cancelled_trial(
    tmp_path: Path,
) -> None:
    from server.evaluation.experiments import load_suite, run_experiment

    data = suite_data()
    data["cases"] = data["cases"][:1]
    data["contrasts"] = []

    async def scenario() -> dict[str, Any]:
        selected, config, model = (
            load_suite(json.dumps(data)),
            ModelConfig(model="synthetic"),
            Model(),
        )
        model.gate = asyncio.Event()
        task = asyncio.create_task(
            run_experiment(selected, config, model, tmp_path / "run")
        )
        for _ in range(100):
            if model.requests:
                break
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        original = min((tmp_path / "run/exports").glob("*.json"))
        before = original.read_bytes()
        model.gate.set()
        report = await run_experiment(
            selected, config, model, tmp_path / "run", resume=True
        )
        assert original.read_bytes() == before
        return report

    report = asyncio.run(scenario())
    assert report["trials_expected"] == 3 and report["decision_captures"] == 2
    assert report["status_counts"] == {"cancelled": 1, "captured": 2}


def test_equal_numeric_timeout_values_do_not_change_run_identity(
    tmp_path: Path,
) -> None:
    from server.evaluation.experiments import run_experiment

    config, model, folder = ModelConfig(model="synthetic"), Model(), tmp_path / "run"
    first = asyncio.run(
        run_experiment(suite(), config, model, folder, timeout_seconds=1)
    )
    again = asyncio.run(
        run_experiment(suite(), config, model, folder, timeout_seconds=1.0, resume=True)
    )
    assert again == first


def test_frozen_actual_capture_fixture_has_complete_engineering_target() -> None:
    from server.evaluation.experiments import load_suite

    path = (
        Path(__file__).resolve().parents[2]
        / "src/server/evaluation/fixtures/mechanism-capture-v1.json"
    )
    selected = load_suite(path.read_text())
    assert selected.purpose == "mechanism_capture"
    assert len(selected.cases) == 40 and len(selected.contrasts) == 12
    assert selected.job_description_text
    assert all(
        e.statement in selected.job_description_text for e in selected.profile.evidence
    )
    assert all(c.scripted_answer_origin == "synthetic" for c in selected.cases)


@pytest.mark.parametrize("orphan", [False, True])
def test_consistent_hash_cannot_turn_missing_model_decision_into_capture(
    tmp_path: Path,
    orphan: bool,
) -> None:
    from server.evaluation.experiments import load_suite, run_experiment
    from server.evaluation.models import canonical_hash

    data = suite_data()
    data["cases"] = data["cases"][:1]
    data["contrasts"] = []
    config = ModelConfig(model="synthetic")

    async def initial() -> None:
        model = Model()
        model.gate = asyncio.Event()
        await run_experiment(
            load_suite(json.dumps(data)),
            config,
            model,
            tmp_path / "run",
            timeout_seconds=0.02,
        )

    asyncio.run(initial())
    if orphan:
        (tmp_path / "run/report.json").unlink()
        min((tmp_path / "run/receipts").glob("*.json")).unlink()
        min((tmp_path / "run/exports").glob("*.json")).unlink()
        min((tmp_path / "run/outcomes").glob("*.json")).unlink()
        asyncio.run(
            run_experiment(
                load_suite(json.dumps(data)),
                config,
                Model(),
                tmp_path / "run",
                timeout_seconds=0.02,
                resume=True,
            )
        )
    (tmp_path / "run/report.json").unlink()
    path = min((tmp_path / "run/receipts").glob("*.json"))
    receipt = json.loads(path.read_text())
    receipt["decision_recorded"] = True
    receipt["action"] = "transition"
    receipt["receipt_hash"] = canonical_hash(
        {k: v for k, v in receipt.items() if k != "receipt_hash"}
    )
    path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError):
        asyncio.run(
            run_experiment(
                load_suite(json.dumps(data)),
                config,
                Model(),
                tmp_path / "run",
                timeout_seconds=0.02,
                resume=True,
            )
        )


@pytest.mark.parametrize("mutation", ["profile_notes", "scripted_answer"])
def test_recovery_requires_frozen_profile_and_scripted_answer(
    tmp_path: Path, mutation: str
) -> None:
    import hashlib

    from server.evaluation.experiments import run_experiment
    from server.evaluation.models import canonical_hash

    config, folder = ModelConfig(model="synthetic"), tmp_path / "run"
    asyncio.run(run_experiment(suite(), config, Model(), folder))
    (folder / "report.json").unlink()
    export = min((folder / "exports").glob("*.json"))
    receipt = folder / "receipts" / export.name
    data = json.loads(export.read_text())
    if mutation == "profile_notes":
        data["profile"]["design_notes"].append("changed source")
    else:
        for state in [data["snapshot"], data["result"]]:
            state["submitted_answers"][0]["text"] += " changed"
        message = data["model_calls"][-1]["request"]["request"]["messages"][-1]
        payload = json.loads(message["content"])
        payload["task"]["latest_answer"] += " changed"
        message["content"] = json.dumps(payload)
    export.write_text(json.dumps(data))
    record = json.loads(receipt.read_text())
    record["export_sha256"] = hashlib.sha256(export.read_bytes()).hexdigest()
    record["receipt_hash"] = canonical_hash(
        {k: v for k, v in record.items() if k != "receipt_hash"}
    )
    receipt.write_text(json.dumps(record))
    with pytest.raises(ValueError):
        asyncio.run(run_experiment(suite(), config, Model(), folder, resume=True))


def test_resume_rejects_orphan_intent_from_a_different_trial(tmp_path: Path) -> None:
    from server.evaluation.experiments import run_experiment

    config, folder = ModelConfig(model="synthetic"), tmp_path / "run"
    asyncio.run(run_experiment(suite(), config, Model(), folder))
    (folder / "report.json").unlink()
    name = min((folder / "receipts").glob("*.json")).name
    (folder / "receipts" / name).unlink()
    (folder / "exports" / name).unlink()
    (folder / "outcomes" / name).unlink()
    intent = folder / "intents" / name
    data = json.loads(intent.read_text())
    data["case_id"] = "another-case"
    intent.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        asyncio.run(run_experiment(suite(), config, Model(), folder, resume=True))


def test_cli_preflight_failure_is_safe_and_does_not_create_a_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import sys

    from server.evaluation import experiments
    from server.ollama_gateway import OllamaCallError

    class Unavailable:
        async def list_models(self) -> None:
            raise OllamaCallError("host_resolution", "private provider message")

    suite_file, config_file, folder = (
        tmp_path / "suite.json",
        tmp_path / "config.json",
        tmp_path / "run",
    )
    suite_file.write_text(json.dumps(suite_data()))
    config_file.write_text(ModelConfig(model="synthetic").model_dump_json())
    monkeypatch.setattr(
        experiments.ollama_gateway, "get_ollama_gateway", lambda: Unavailable()
    )
    monkeypatch.setattr(
        sys, "argv", ["experiments", str(suite_file), str(config_file), str(folder)]
    )
    assert experiments.main() == 3
    output = capsys.readouterr()
    assert json.loads(output.err)["code"] == "host_resolution"
    assert "private provider message" not in output.err + output.out
    assert not folder.exists()


@pytest.mark.parametrize(
    "wire_body",
    [
        b"SYNTHETIC_INVALID_OUTPUT",
        b'{"model":"synthetic","message":{"role":"assistant","content":"SYNTHETIC_INVALID_OUTPUT"},"done":true}',
    ],
)
def test_rejected_gateway_bodies_are_preserved_before_validation(
    tmp_path: Path, wire_body: bytes
) -> None:
    import base64

    import httpx

    from server.evaluation.experiments import load_suite, run_experiment
    from server.ollama_gateway import OllamaGateway
    from server.settings import get_settings

    data = suite_data()
    data["cases"] = data["cases"][:1]
    data["contrasts"] = []
    gateway = OllamaGateway(
        get_settings(),
        resolver=lambda: "http://synthetic",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=wire_body)
        ),
    )
    result = asyncio.run(
        run_experiment(
            load_suite(json.dumps(data)),
            ModelConfig(model="synthetic"),
            gateway,
            tmp_path / "run",
        )
    )
    assert result["status_counts"] == {"generation_failed": 3}
    outcomes = list((tmp_path / "run/outcomes").glob("*.json"))
    assert len(outcomes) == 3
    for path in outcomes:
        original = json.loads(path.read_text())
        assert len(original["provider_calls"]) == 2
        for call in original["provider_calls"]:
            assert call["error_code"] == "invalid_output"
            assert base64.b64decode(call["responses"][0]["body_base64"]) == wire_body


def test_recovery_preserves_timeout_outcome_and_elapsed_time(tmp_path: Path) -> None:
    from server.evaluation.experiments import load_suite, run_experiment

    data = suite_data()
    data["cases"] = data["cases"][:1]
    data["contrasts"] = []
    selected, config, folder = (
        load_suite(json.dumps(data)),
        ModelConfig(model="synthetic"),
        tmp_path / "run",
    )

    async def initial() -> dict[str, Any]:
        model = Model()
        model.gate = asyncio.Event()
        return await run_experiment(
            selected, config, model, folder, timeout_seconds=0.02
        )

    before = asyncio.run(initial())
    receipt = min((folder / "receipts").glob("*.json"))
    elapsed = json.loads(receipt.read_text())["elapsed_seconds"]
    receipt.unlink()
    (folder / "report.json").unlink()
    after = asyncio.run(
        run_experiment(
            selected, config, Model(), folder, timeout_seconds=0.02, resume=True
        )
    )
    assert after["status_counts"] == before["status_counts"] == {"timeout": 3}
    assert after["reconciled_receipts"] == 1
    assert json.loads(receipt.read_text())["elapsed_seconds"] == elapsed


def test_resume_freezes_gateway_timeout_policy(tmp_path: Path) -> None:
    import httpx

    from server.evaluation.experiments import run_experiment
    from server.ollama_gateway import OllamaGateway
    from server.settings import get_settings

    settings = get_settings()
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, content=b"bad output")
    )
    first = OllamaGateway(
        settings, resolver=lambda: "http://synthetic", transport=transport
    )
    asyncio.run(
        run_experiment(suite(), ModelConfig(model="synthetic"), first, tmp_path / "run")
    )
    changed_timeout = settings.ollama_generation_timeout_seconds + 1
    changed = settings.model_copy(
        update={"ollama_generation_timeout_seconds": changed_timeout}
    )
    second = OllamaGateway(
        changed, resolver=lambda: "http://synthetic", transport=transport
    )
    with pytest.raises(ValueError):
        asyncio.run(
            run_experiment(
                suite(),
                ModelConfig(model="synthetic"),
                second,
                tmp_path / "run",
                resume=True,
            )
        )


def test_resume_freezes_response_parser_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from server import experiment_response
    from server.evaluation.experiments import run_experiment

    source = tmp_path / "parser.py"
    source.write_text("parser revision one")
    monkeypatch.setattr(experiment_response, "__file__", str(source))
    config = ModelConfig(model="synthetic")
    asyncio.run(run_experiment(suite(), config, Model(), tmp_path / "run"))
    source.write_text("parser revision two")
    with pytest.raises(ValueError):
        asyncio.run(
            run_experiment(suite(), config, Model(), tmp_path / "run", resume=True)
        )


def test_run_freezes_caller_inputs_before_awaiting_model(tmp_path: Path) -> None:
    from server.evaluation.experiments import run_experiment

    async def scenario() -> None:
        selected, config, model = suite(), ModelConfig(model="synthetic"), Model()
        model.gate = asyncio.Event()
        task = asyncio.create_task(
            run_experiment(selected, config, model, tmp_path / "run")
        )
        for _ in range(100):
            if model.requests:
                break
            await asyncio.sleep(0.01)
        selected.cases[0].answer_text = "MUTATED SCRIPT"
        config.model = "changed-model"
        model.gate.set()
        await task

    asyncio.run(scenario())
    data = [
        json.loads(path.read_text())
        for path in sorted((tmp_path / "run/exports").glob("*.json"))
    ]
    assert all(item["configuration"]["config"]["model"] == "synthetic" for item in data)
    assert (
        data[0]["snapshot"]["submitted_answers"][0]["text"]
        == "  비용을 비교했습니다.\n"
    )


def test_gateway_response_observation_is_task_local_and_resets_after_failure() -> None:
    import httpx

    from server.ollama_gateway import OllamaCallError, OllamaGateway, observe_responses
    from server.settings import get_settings

    async def scenario() -> None:
        observed = []
        gateway = OllamaGateway(
            get_settings(),
            resolver=lambda: "http://synthetic",
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, content=b"not JSON")
            ),
        )

        async def capture() -> None:
            with observe_responses(observed.append):
                with pytest.raises(OllamaCallError):
                    await gateway.list_models()

        async def ordinary() -> None:
            with pytest.raises(OllamaCallError):
                await gateway.list_models()

        await asyncio.gather(capture(), ordinary())
        await ordinary()
        assert len(observed) == 1 and observed[0].body == b"not JSON"

    asyncio.run(scenario())


def test_gateway_capture_does_not_expose_raw_body_in_public_api_error() -> None:
    import httpx

    from server.main import app
    from server.ollama_gateway import OllamaGateway, get_ollama_gateway
    from server.settings import get_settings

    async def scenario() -> None:
        gateway = OllamaGateway(
            get_settings(),
            resolver=lambda: "http://synthetic",
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, content=b"PRIVATE_REJECTED_BODY")
            ),
        )
        previous = app.dependency_overrides.copy()
        app.dependency_overrides[get_ollama_gateway] = lambda: gateway
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/api/experiments/chat",
                    json={
                        "request_id": "safe-error",
                        "request": {
                            "model": "synthetic",
                            "messages": [{"role": "user", "content": "synthetic"}],
                            "format": {"type": "object"},
                        },
                        "expose_thinking": False,
                    },
                )
                assert response.status_code == 502
                assert set(response.json()) == {
                    "code",
                    "message",
                    "request_id",
                    "retryable",
                }
                assert "PRIVATE_REJECTED_BODY" not in response.text
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous)

    asyncio.run(scenario())


def test_cli_keeps_missing_outcome_distinct_from_known_generation_failure(
    tmp_path: Path,
) -> None:
    import subprocess
    import sys

    from server.evaluation.experiments import run_experiment

    config, folder = ModelConfig(model="synthetic"), tmp_path / "run"
    suite_file, config_file = tmp_path / "suite.json", tmp_path / "config.json"
    suite_file.write_text(json.dumps(suite_data()))
    config_file.write_text(config.model_dump_json())
    asyncio.run(run_experiment(suite(), config, Model(), folder))
    (folder / "report.json").unlink()
    name = min((folder / "receipts").glob("*.json")).name
    (folder / "receipts" / name).unlink()
    (folder / "outcomes" / name).unlink()
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "server.evaluation.experiments",
            str(suite_file),
            str(config_file),
            str(folder),
            "--resume",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["status_counts"]["missing_capture_metadata"] == 1
    assert report["G1_status"] == "NOT_EVALUATED"
