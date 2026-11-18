"""Usage is measured metadata, never inferred cached-token savings."""

import json
from typing import Any

import pytest
from pydantic import ValidationError

from server.experiment_response import parse_experiment_response
from server.interview_context import CONTEXT_INSTRUCTION
from server.interview_sessions import InterviewSessions
from server.ollama_types import ExperimentRequest, GenerationMetrics

pytestmark = pytest.mark.unit


def recorded_call(response: Any) -> dict[str, Any]:
    return {
        "request": {
            "request_id": "synthetic-usage",
            "request": {
                "messages": [
                    {"role": "system", "content": "합성 입력"},
                    {"role": "user", "content": '{"context":{},"task":{}}'},
                ]
            },
        },
        "outcome": "returned",
        "response": response,
    }


def test_cached_prompt_count_is_optional_and_preserved() -> None:
    metrics = GenerationMetrics.model_validate(
        {"prompt_eval_count": 100, "prompt_eval_cached_count": 80, "eval_count": 10}
    )
    assert metrics.prompt_eval_cached_count == 80
    assert GenerationMetrics().prompt_eval_cached_count is None
    with pytest.raises(ValidationError):
        GenerationMetrics(prompt_eval_cached_count=-1)


def test_public_generation_trace_keeps_measured_usage_not_raw_record() -> None:
    call = recorded_call(
        {
            "metrics": {"prompt_eval_count": 100, "eval_count": 10},
            "raw_response": {"message": {"content": "synthetic-private-output"}},
            "content": "synthetic-private-output",
        }
    )
    trace = InterviewSessions._generation_trace([call])[0]
    assert trace.metrics is not None
    assert trace.metrics.prompt_eval_count == 100
    assert trace.metrics.prompt_eval_cached_count is None
    assert trace.input_characters == 29
    serialized = json.dumps(trace.model_dump())
    assert "synthetic-private-output" not in serialized
    assert "합성 입력" not in serialized
    assert set(trace.model_dump()) == {
        "request_id",
        "outcome",
        "execution",
        "metrics",
        "input_characters",
        "context_policy",
    }


@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        {"raw_response": {"prompt_eval_count": 100}},
        {"metrics": None},
        {"metrics": []},
        {"metrics": "100"},
        {"metrics": {"prompt_eval_count": -1}},
        {"metrics": {"prompt_eval_count": "100"}},
        {"metrics": {"prompt_eval_count": True}},
        {"metrics": {"eval_count": 10, "unrecognized_count": 100}},
    ],
)
def test_missing_or_invalid_metrics_stay_unmeasured(response: Any) -> None:
    trace = InterviewSessions._generation_trace([recorded_call(response)])[0]
    assert trace.metrics is None
    assert trace.outcome == "returned"
    assert trace.input_characters == 29


def test_cached_count_is_recorded_only_when_provider_reports_it() -> None:
    trace = InterviewSessions._generation_trace(
        [
            recorded_call(
                {
                    "metrics": {
                        "prompt_eval_count": 100,
                        "prompt_eval_cached_count": 80,
                        "eval_count": 10,
                    }
                }
            )
        ]
    )[0]
    assert trace.metrics is not None
    assert trace.metrics.prompt_eval_cached_count == 80


@pytest.mark.parametrize(
    ("context", "system", "expected"),
    [
        ({}, "Additional style: explain source_refs_v1 later", "full"),
        ({"other": "source_refs_v1"}, "합성 입력", "full"),
        ({"context_policy": "future_policy"}, "합성 입력", "full"),
        ({"context_policy": "source_refs_v1"}, CONTEXT_INSTRUCTION, "source_refs_v1"),
        (None, "합성 입력", "full"),
        ("source_refs_v1", "합성 입력", "full"),
    ],
)
def test_context_policy_comes_from_explicit_recorded_context(
    context: Any, system: str, expected: str
) -> None:
    call = recorded_call(None)
    messages = call["request"]["request"]["messages"]
    messages[0]["content"] = system
    messages[1]["content"] = json.dumps({"context": context, "task": {}})
    trace = InterviewSessions._generation_trace([call])[0]
    assert trace.context_policy == expected


def test_historical_unstructured_request_defaults_to_full_policy() -> None:
    call = recorded_call(None)
    call["request"]["request"]["messages"][1]["content"] = "earlier non-JSON input"
    trace = InterviewSessions._generation_trace([call])[0]
    assert trace.context_policy == "full"


def test_provider_cached_count_survives_response_parsing_and_public_trace() -> None:
    request = ExperimentRequest.model_validate(
        {
            "request_id": "synthetic-provider-usage",
            "request": {"model": "synthetic", "messages": [], "format": {}},
        }
    )
    response = parse_experiment_response(
        {
            "model": "synthetic",
            "done": True,
            "done_reason": "stop",
            "message": {"role": "assistant", "content": "{}"},
            "prompt_eval_count": 100,
            "prompt_eval_cached_count": 80,
            "eval_count": 10,
        },
        request,
    )
    call = recorded_call(response.model_dump())
    trace = InterviewSessions._generation_trace([call])[0]
    assert trace.metrics is not None
    assert trace.metrics.prompt_eval_count == 100
    assert trace.metrics.prompt_eval_cached_count == 80
    assert trace.metrics.eval_count == 10
