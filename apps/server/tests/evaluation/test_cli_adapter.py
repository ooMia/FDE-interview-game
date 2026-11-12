"""Public executable and actual accepted-state adapter, no external model."""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from test_interview_loop import FakeModel, decision, loop, question

from server.evaluation.adapter import capture_loop, decision_trial
from server.evaluation.models import DecisionOutput, Versions

pytestmark = pytest.mark.integration
FIXTURE = Path(__file__).parents[2] / "src/server/evaluation/fixtures/synthetic-v1.json"


def cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "server.evaluation", *args],
        capture_output=True,
        text=True,
        check=False,
        env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_json_cli_is_deterministic_and_inconclusive_is_nonzero(tmp_path: Path) -> None:
    first = cli("evaluate", str(FIXTURE))
    second = cli("evaluate", str(FIXTURE))
    assert first.returncode == second.returncode == 2
    assert first.stdout == second.stdout
    report = json.loads(first.stdout)
    assert report["gates"]["G1"]["status"] == "INCONCLUSIVE"
    assert report["dataset_hash"] and report["contract_hash"]
    output = tmp_path / "report.json"
    assert cli("evaluate", str(FIXTURE), "--output", str(output)).returncode == 2
    before = output.read_bytes()
    assert cli("evaluate", str(FIXTURE), "--output", str(output)).returncode == 3
    assert output.read_bytes() == before


def test_contract_and_self_test_commands_are_runnable() -> None:
    contract = cli("contract")
    assert contract.returncode == 0
    assert len(json.loads(contract.stdout)["metrics"]) == 18
    result = cli("self-test")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["known_bad_detected"] == 10
    assert data["counterfactual_pairs"] == 6
    assert data["system_gate_status"] == "INCONCLUSIVE"


@pytest.mark.parametrize(
    "payload", ['{"versions":{},"versions":{}}', '{"a":NaN}', '{"a":Infinity}', "{}"]
)
def test_invalid_json_or_dataset_is_non_success_without_traceback(
    tmp_path: Path, payload: str
) -> None:
    path = tmp_path / "input.json"
    path.write_text(payload)
    result = cli("evaluate", str(path))
    assert result.returncode == 3
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "action,expected,followup",
    [
        ("confirm", "clarify", True),
        ("deepen", "deepen", True),
        ("transition", "move_on", False),
    ],
)
def test_real_loop_adapter_preserves_action_quote_and_missing_semantics(
    action: str, expected: str, followup: bool
) -> None:
    model = FakeModel(question(), decision(action, next_question=question()))
    engine = loop(model)
    first = asyncio.run(engine.start())
    asyncio.run(
        engine.submit_answer(
            first.question_id, "submission-1", "I used a Python adapter."
        )
    )
    versions = Versions(
        **{
            name: "test-v1"
            for name in [
                "dataset_version",
                "gold_version",
                "rubric_version",
                "prompt_version",
                "model_version",
                "suite_version",
                "judge_version",
            ]
        },
        contract_version="0.1.0",
    )
    captured = capture_loop(
        engine, versions, prompt_text="Exact synthetic system prompt"
    )
    assert captured.raw_model_responses_available is False
    assert "job_description_raw" in captured.missing_inputs
    item = captured.decisions[0]
    assert item.action == expected and item.asked_followup is followup
    assert item.runtime_action == action and item.citation.quote == "Python adapter"
    source = next(
        a.text for a in captured.artifacts if a.artifact_id == item.citation.artifact_id
    )
    assert source[item.citation.start : item.citation.end] == "Python adapter"
    trial = decision_trial(item, ["c1"], trial_index=1)
    output = DecisionOutput.model_validate(trial.raw_output)
    assert output.claims[0].support is None
    assert output.action == expected


def test_saved_report_contains_replayable_input_snapshot(tmp_path: Path) -> None:
    output = tmp_path / "replay-report.json"
    assert cli("evaluate", str(FIXTURE), "--output", str(output)).returncode == 2
    saved = json.loads(output.read_text())
    replay = tmp_path / "input.json"
    replay.write_text(json.dumps(saved["dataset_snapshot"]))
    replayed = json.loads(cli("evaluate", str(replay)).stdout)
    assert replayed == saved
