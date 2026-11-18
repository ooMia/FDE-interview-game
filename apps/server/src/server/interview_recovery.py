"""Rebuild a validated interrupted loop without replaying accepted model calls."""

from fde_profile import JobProfile

from .api.contracts import AnswerSubmit
from .interview_loop import (
    InterviewAnswer,
    InterviewDecision,
    InterviewLoop,
    InterviewModel,
    InterviewQuestion,
)
from .interview_storage import StoredInterview


def restore_loop(
    record: StoredInterview, model: InterviewModel
) -> tuple[InterviewLoop, AnswerSubmit | None]:
    snapshot, result, config = record.snapshot, record.result, record.configuration
    if snapshot.status != "interrupted" or result.reflection_submitted:
        raise ValueError("Only an interrupted, unreflected interview can resume")
    questions, submissions, decisions = (
        snapshot.questions,
        snapshot.submitted_answers,
        result.decisions,
    )
    if not (len(decisions) <= len(submissions) <= len(questions) <= len(decisions) + 1):
        raise ValueError("Invalid checkpoint sequence")
    if len({q.question_id for q in questions}) != len(questions) or len(
        {a.submission_id for a in submissions}
    ) != len(submissions):
        raise ValueError("Duplicate checkpoint IDs")
    loop = InterviewLoop(
        JobProfile.model_validate(record.profile),
        config.materials_text,
        config.config,
        model,
        max_regular=config.max_regular,
        max_followups=config.max_followups,
        context_policy=config.context_policy,
    )
    loop.interview_id = snapshot.interview_id
    for q in questions:
        loop._check_bases(q.bases, initial=not loop.questions)
        loop.questions.append(
            InterviewQuestion(
                q.question_id,
                q.bundle_id,
                "regular" if q.kind == "regular" else "followup",
                q.text,
                q.intent,
                tuple(q.bases),
            )
        )
    for index, d in enumerate(decisions):
        answer = submissions[index]
        if (
            d.question_id != questions[index].question_id
            or answer.question_id != d.question_id
            or answer.submission_id != d.submission_id
            or not d.observed_quote.strip()
            or d.observed_quote not in answer.text
        ):
            raise ValueError("Invalid accepted decision checkpoint")
        loop._check_bases(d.bases)
        loop.answers.append(
            InterviewAnswer(answer.submission_id, answer.question_id, answer.text)
        )
        loop.decisions.append(
            InterviewDecision(
                d.question_id,
                d.submission_id,
                d.action,
                d.observed_quote,
                d.observation,
                d.unknowns,
                d.reason,
                tuple(d.bases),
                d.request_id,
            )
        )
    loop.regular_count = sum(q.kind == "regular" for q in loop.questions)
    if (
        loop.regular_count != snapshot.regular_question_count
        or loop.regular_count > loop.max_regular
    ):
        raise ValueError("Invalid regular count")
    last_regular = max(
        (i for i, q in enumerate(loop.questions) if q.kind == "regular"), default=-1
    )
    loop.followup_count = len(loop.questions) - last_regular - 1
    if loop.followup_count > loop.max_followups:
        raise ValueError("Invalid followup count")
    loop.current_question = loop.questions[-1] if loop.questions else None
    loop.status = "active" if loop.questions else "ready"
    return loop, _pending_answer(loop, record)


def _pending_answer(
    loop: InterviewLoop, record: StoredInterview
) -> AnswerSubmit | None:
    submissions = record.snapshot.submitted_answers
    if len(submissions) <= len(record.result.decisions):
        return None
    answer = submissions[-1]
    if (
        loop.current_question is None
        or answer.question_id != loop.current_question.question_id
    ):
        raise ValueError("Pending answer targets another question")
    return AnswerSubmit.model_validate(answer.model_dump(exclude={"received_at"}))
