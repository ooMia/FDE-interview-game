"""Feedback references real conversation and is only available after reflection."""

import asyncio
import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import (
    AnswerSubmit,
    InterviewResult,
    ReflectionItem,
    ReflectionSubmit,
)
from server.interview_sessions import InterviewSessions

pytestmark = pytest.mark.integration


def test_feedback_survives_restart_and_references_actual_evidence(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        path = tmp_path / "feedback.sqlite3"
        manager, model = InterviewSessions(db_path=path), Model()
        ident = manager.create(profile(), body(), model).interview_id
        ready = await settled(manager, ident)
        assert ready.current_question
        manager.submit(
            ident,
            AnswerSubmit(
                submission_id="a",
                question_id=ready.current_question.question_id,
                text="두 대안을 실제로 비교했습니다.",
                input_mode="manual",
            ),
        )
        await settled(manager, ident)
        assert manager.result(ident).practice_feedback == []
        reflection = ReflectionSubmit(
            items=[
                ReflectionItem(
                    text="측정 조건을 더 명확히 설명하고 싶다.",
                    submission_id="a",
                    was_known=False,
                    useful=True,
                )
            ]
        )
        result = manager.reflect(ident, reflection)
        item = result.practice_feedback[0]
        assert item.submission_id == "a"
        assert item.question_id == ready.current_question.question_id
        assert item.observed_quote in result.submitted_answers[0].text
        assert item.reflection == reflection.items[0].text
        assert item.unknowns == result.decisions[0].unknowns
        assert item.next_action
        assert (
            result.score is None and result.feedback is None and not result.assessments
        )
        for field, forged in {
            "question_id": "unrelated",
            "submission_id": "unrelated",
            "observed_quote": "원문에 없는 인용",
            "reflection": "사용자가 적지 않은 복기",
            "observation": "모델에 없는 관찰",
        }.items():
            payload = result.model_dump(mode="json")
            payload["practice_feedback"][0][field] = forged
            with pytest.raises(ValidationError):
                InterviewResult.model_validate_json(json.dumps(payload))
        assert len(model.requests) == 2
        await manager.close()
        restored = InterviewSessions(db_path=path)
        assert restored.result(ident).practice_feedback == result.practice_feedback
        assert (
            restored.reflect(ident, reflection).practice_feedback
            == result.practice_feedback
        )
        await restored.close()

    asyncio.run(run())
