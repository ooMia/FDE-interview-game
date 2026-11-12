"""Durable user records, with no automatic generation after restart."""

import asyncio
import json
from pathlib import Path

import pytest
from test_interview_sessions import Model, body, profile, settled

from server.api.contracts import AnswerSubmit, ReflectionSubmit
from server.evaluation.runtime_review import read_runtime_export
from server.interview_sessions import InterviewOperationError, InterviewSessions

pytestmark = pytest.mark.integration


async def completed(manager: InterviewSessions, model: Model) -> str:
    initial = manager.create(
        profile(), body().model_copy(update={"profile_id": profile().profile_id}), model
    )
    ready = await settled(manager, initial.interview_id)
    assert ready.current_question is not None
    manager.submit(
        initial.interview_id,
        AnswerSubmit(
            submission_id="saved-answer",
            question_id=ready.current_question.question_id,
            text="  합성 비용 비교 답변입니다.\n",
            input_mode="manual",
        ),
    )
    assert (await settled(manager, initial.interview_id)).status == "completed"
    return initial.interview_id


def test_completed_record_and_original_payload_survive_new_service(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        database = tmp_path / "private" / "interviews.sqlite3"
        first = InterviewSessions(db_path=database)
        ident = await completed(first, Model())
        expected = first.export(ident)
        await first.close()
        second = InterviewSessions(db_path=database)
        assert second.list()[0].interview_id == ident
        assert second.get(ident).status == "completed"
        actual = second.export(ident)
        assert actual["model_calls"] == expected["model_calls"]
        assert actual["materials_text"] == expected["materials_text"]
        assert actual["result"] == expected["result"]
        assert actual["storage"] == "local_sqlite"
        assert (
            second.result(ident).submitted_answers[0].text
            == "  합성 비용 비교 답변입니다.\n"
        )
        assert (
            read_runtime_export(json.dumps(actual, ensure_ascii=False)).interview_id
            == ident
        )
        await second.close()

    asyncio.run(scenario())


def test_recovery_keeps_confirmed_answer_and_stops_inflight_generation(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        database = tmp_path / "interviews.sqlite3"
        first, model = InterviewSessions(db_path=database), Model()
        initial = first.create(
            profile(),
            body().model_copy(update={"profile_id": profile().profile_id}),
            model,
        )
        ready = await settled(first, initial.interview_id)
        assert ready.current_question
        model.gate = asyncio.Event()
        first.submit(
            initial.interview_id,
            AnswerSubmit(
                submission_id="inflight",
                question_id=ready.current_question.question_id,
                text="아직 모델 응답을 기다리는 확정 답변",
                input_mode="manual",
            ),
        )
        await asyncio.sleep(0)
        second = InterviewSessions(db_path=database)
        restored = second.get(initial.interview_id)
        assert restored.status == "interrupted"
        assert restored.current_question is None
        assert restored.last_error and "재시작" in restored.last_error.message
        assert (
            restored.submitted_answers[0].text == "아직 모델 응답을 기다리는 확정 답변"
        )
        assert second.result(initial.interview_id).decisions == []
        with pytest.raises(InterviewOperationError):
            second.submit(
                initial.interview_id,
                AnswerSubmit(
                    submission_id="new",
                    question_id="q1",
                    text="새 답변",
                    input_mode="manual",
                ),
            )
        assert len(model.requests) == 2
        await first.close()
        await second.close()

    asyncio.run(scenario())


def test_recovered_reflection_is_saved_and_cannot_be_replaced(tmp_path: Path) -> None:
    async def scenario() -> None:
        database = tmp_path / "interviews.sqlite3"
        first = InterviewSessions(db_path=database)
        ident = await completed(first, Model())
        await first.close()
        second = InterviewSessions(db_path=database)
        reflection = ReflectionSubmit.model_validate(
            {
                "items": [
                    {
                        "submission_id": "saved-answer",
                        "text": "검증 범위를 설명하자",
                        "was_known": False,
                        "useful": True,
                    }
                ]
            }
        )
        second.reflect(ident, reflection)
        await second.close()
        third = InterviewSessions(db_path=database)
        assert third.result(ident).reflections == reflection.items
        assert third.reflect(ident, reflection).reflection_submitted
        with pytest.raises(InterviewOperationError):
            third.reflect(ident, ReflectionSubmit(items=[]))
        await third.close()

    asyncio.run(scenario())


def test_duplicate_creation_after_restart_never_regenerates(tmp_path: Path) -> None:
    async def scenario() -> None:
        database = tmp_path / "interviews.sqlite3"
        first = InterviewSessions(db_path=database)
        ident = await completed(first, Model())
        await first.close()
        second, model = InterviewSessions(db_path=database), Model()
        assert (
            second.create(
                profile(),
                body().model_copy(update={"profile_id": profile().profile_id}),
                model,
            ).interview_id
            == ident
        )
        assert model.requests == []
        with pytest.raises(InterviewOperationError):
            second.create(
                profile(),
                body()
                .model_copy(update={"profile_id": profile().profile_id})
                .model_copy(update={"materials_text": "다른 자료"}),
                model,
            )
        await second.close()

    asyncio.run(scenario())


def test_deleted_record_does_not_return_after_restart(tmp_path: Path) -> None:
    async def scenario() -> None:
        database = tmp_path / "interviews.sqlite3"
        first = InterviewSessions(db_path=database)
        ident = await completed(first, Model())
        first.delete(ident)
        assert first.list() == []
        await first.close()
        second = InterviewSessions(db_path=database)
        assert second.list() == []
        with pytest.raises(InterviewOperationError):
            second.export(ident)
        await second.close()

    asyncio.run(scenario())


def test_active_interview_must_be_stopped_before_deletion(tmp_path: Path) -> None:
    async def scenario() -> None:
        first = InterviewSessions(db_path=tmp_path / "interviews.sqlite3")
        initial = first.create(
            profile(),
            body().model_copy(update={"profile_id": profile().profile_id}),
            Model(),
        )
        await settled(first, initial.interview_id)
        with pytest.raises(InterviewOperationError):
            first.delete(initial.interview_id)
        first.interrupt(initial.interview_id)
        first.delete(initial.interview_id)
        assert first.list() == []
        await first.close()

    asyncio.run(scenario())


def test_corrupt_database_does_not_silently_become_empty_history(
    tmp_path: Path,
) -> None:
    database = tmp_path / "interviews.sqlite3"
    database.write_bytes(b"invalid database")
    with pytest.raises(Exception, match="저장"):
        InterviewSessions(db_path=database)
