"""Documented fictional policy reaches generation without hiring scores."""

import asyncio
import json

import pytest
from test_interview_sessions import Model, body, profile, settled

from server.interview_sessions import InterviewSessions

pytestmark = pytest.mark.unit


def test_full_fictional_style_and_six_review_headings_reach_model() -> None:
    async def run() -> None:
        sessions, model, job = InterviewSessions(), Model(), profile()
        created = sessions.create(job, body(), model)
        ready = await settled(sessions, created.interview_id)
        policy = json.loads(model.requests[0].request.messages[-1].content)["context"][
            "practice_only"
        ]
        assert policy["fictional"] is True
        assert policy["tone"] == job.persona.tone
        assert policy["questioning_style"] == job.persona.questioning_style
        assert policy["competency_priority"] == job.persona.priority_competency_ids
        assert policy["reactions"] == job.persona.reactions.model_dump()
        assert policy["clarification_style"] == job.persona.clarification_style
        assert set(policy["question_quality_review"]) == {
            "relevant",
            "context_aware",
            "open",
            "non_redundant",
            "grounded",
            "non_deficit_seeking",
        }
        assert ready.persona.fictional is True
        assert ready.persona.objective == job.persona.objective
        assert ready.persona.questioning_style == job.persona.questioning_style
        assert "weight" not in json.dumps(policy) and "anchors" not in json.dumps(
            policy
        )
        await sessions.close()

    asyncio.run(run())
