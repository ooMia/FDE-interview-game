"""Synthetic wire-contract checks; no provider or persistence."""

import pytest
from fde_profile import JobProfile
from pydantic import ValidationError

from server.api.contracts import (
    AnswerSubmit,
    ApiError,
    ExperimentRequest,
    InterviewResult,
    InterviewSnapshot,
    ProfileDetail,
)

pytestmark = pytest.mark.unit


def test_answer_preserves_submitted_text() -> None:
    answer = AnswerSubmit(
        submission_id="s1", question_id="q1", text="  합성 답변\n", input_mode="manual"
    )
    assert answer.text == "  합성 답변\n"


@pytest.mark.parametrize(
    "changes",
    [{"text": " \n"}, {"question_id": ""}, {"input_mode": "audio"}, {"extra": True}],
)
def test_answer_rejects_invalid_wire_input(changes: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        AnswerSubmit.model_validate(
            {
                "submission_id": "s1",
                "question_id": "q1",
                "text": "합성 답변",
                "input_mode": "manual",
                **changes,
            }
        )


def test_interrupted_has_no_assessment() -> None:
    result = InterviewResult(
        interview_id="i1",
        outcome="interrupted",
        score=None,
        assessments=[],
        feedback=None,
    )
    assert result.model_dump()["score"] is None
    with pytest.raises(ValidationError):
        InterviewResult(
            interview_id="i1",
            outcome="interrupted",
            score=0.0,
            assessments=[],
            feedback=None,
        )


def test_contract_schemas_reuse_existing_models() -> None:
    assert ProfileDetail is JobProfile
    assert "score" not in InterviewSnapshot.model_fields
    schema = ExperimentRequest.model_json_schema()
    assert schema["$defs"]["ChatRequest"]["properties"]["stream"]["const"] is False
    assert (
        ApiError(code="not_implemented", message="Not implemented").retryable is False
    )
