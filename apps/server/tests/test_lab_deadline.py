"""Absolute server deadlines are independent of browser clocks."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit
from server.interview_sessions import InterviewOperationError, InterviewSessions
from server.ollama_types import ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit


class Clock:
    def __init__(self) -> None:
        self.value = datetime(2026, 11, 12, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.value

    def advance(self, seconds: int) -> None:
        self.value += timedelta(seconds=seconds)


def test_deadline_is_absolute_and_expired_submission_does_not_append() -> None:
    async def run() -> None:
        clock, model = Clock(), Model()
        sessions = InterviewSessions(clock=clock)
        created = sessions.create(profile(), body(duration_seconds=60), model)
        assert created.interview_deadline == clock() + timedelta(seconds=60)
        assert created.question_deadline is None
        ready = await settled(sessions, created.interview_id)
        assert ready.current_question
        clock.advance(60)
        with pytest.raises(InterviewOperationError, match="15분|제한 시간"):
            sessions.submit(
                created.interview_id,
                AnswerSubmit(
                    submission_id="late",
                    question_id=ready.current_question.question_id,
                    text="합성 늦은 답변",
                    input_mode="manual",
                ),
            )
        expired = sessions.get(created.interview_id)
        assert expired.status == "interrupted" and expired.current_question is None
        assert expired.submitted_answers == []
        assert expired.last_error and expired.last_error.code == "conflict"
        assert not expired.last_error.retryable and len(model.requests) == 1
        await sessions.close()

    asyncio.run(run())


def test_late_model_ignoring_cancel_cannot_commit_decision() -> None:
    class LateModel(Model):
        async def chat(self, body: ExperimentRequest) -> ExperimentResult:
            if self.gate is not None:
                try:
                    await self.gate.wait()
                except asyncio.CancelledError:
                    await self.gate.wait()
            return await super().chat(body)

    async def run() -> None:
        clock, model = Clock(), LateModel()
        sessions = InterviewSessions(clock=clock)
        created = sessions.create(profile(), body(duration_seconds=60), model)
        ready = await settled(sessions, created.interview_id)
        assert ready.current_question
        model.gate = asyncio.Event()
        sessions.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="saved",
                question_id=ready.current_question.question_id,
                text="합성 보존 답변",
                input_mode="manual",
            ),
        )
        await asyncio.sleep(0)
        clock.advance(60)
        assert sessions.get(created.interview_id).status == "interrupted"
        await asyncio.sleep(0)
        model.gate.set()
        for _ in range(10):
            await asyncio.sleep(0)
        view = sessions.get(created.interview_id)
        assert len(view.submitted_answers) == 1 and view.decisions == []
        assert sessions.result(created.interview_id).decisions == []
        assert view.generation_trace[-1].outcome == "cancelled"
        with pytest.raises(InterviewOperationError):
            sessions.retry(created.interview_id)
        await sessions.close()

    asyncio.run(run())


def test_completed_outcome_and_deadline_survive_restart(tmp_path: Path) -> None:
    async def run() -> None:
        clock, model = Clock(), Model()
        db = tmp_path / "deadline.sqlite3"
        sessions = InterviewSessions(clock=clock, db_path=db)
        created = sessions.create(profile(), body(duration_seconds=60), model)
        ready = await settled(sessions, created.interview_id)
        assert ready.current_question
        sessions.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="done",
                question_id=ready.current_question.question_id,
                text="합성 완료 답변",
                input_mode="manual",
            ),
        )
        assert (await settled(sessions, created.interview_id)).status == "completed"
        clock.advance(120)
        assert sessions.get(created.interview_id).status == "completed"
        await sessions.close()
        restored = InterviewSessions(clock=clock, db_path=db)
        assert restored.get(created.interview_id).status == "completed"
        assert (
            restored.get(created.interview_id).interview_deadline
            == created.interview_deadline
        )
        await restored.close()

    asyncio.run(run())


def test_expired_checkpoint_cannot_resume_or_reset_clock(tmp_path: Path) -> None:
    async def run() -> None:
        clock, model = Clock(), Model()
        db = tmp_path / "resume.sqlite3"
        first = InterviewSessions(clock=clock, db_path=db)
        created = first.create(profile(), body(duration_seconds=60), model)
        await settled(first, created.interview_id)
        first.interrupt(created.interview_id)
        await first.close()
        clock.advance(60)
        second, new_model = InterviewSessions(clock=clock, db_path=db), Model()
        with pytest.raises(InterviewOperationError, match="15분|제한 시간"):
            second.resume(created.interview_id, "resume-expired", new_model)
        assert not new_model.requests
        assert (
            second.get(created.interview_id).interview_deadline
            == created.interview_deadline
        )
        await second.close()

    asyncio.run(run())


def test_generation_budget_cancels_wait_without_retry() -> None:
    async def run() -> None:
        clock, model = Clock(), Model()
        sessions = InterviewSessions(clock=clock, retry_delay=0)
        model.gate = asyncio.Event()
        created = sessions.create(profile(), body(duration_seconds=60), model)
        clock.value += timedelta(seconds=59.99)
        await asyncio.sleep(0.03)
        expired = sessions.get(created.interview_id)
        assert expired.status == "interrupted"
        assert expired.last_error and expired.last_error.code == "conflict"
        assert len(model.requests) == 1
        assert expired.generation_trace[0].outcome == "cancelled"
        await sessions.close()

    asyncio.run(run())
