"""Reject repeated fresh provider questions while preserving the submitted answer."""

import asyncio
import json

import pytest
from jsonschema import Draft202012Validator
from test_interview_sessions import body, profile, settled
from test_source_contract import SourceIdModel

from server.api.contracts import AnswerSubmit
from server.interview_sessions import InterviewSessions
from server.ollama_types import ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit


class RepeatedQuestionModel(SourceIdModel):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.next_text = text

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        result = await super().chat(body)
        assert isinstance(result.value, dict)
        if "answer_ref" not in result.value:
            return result
        value = {
            **result.value,
            "next_question": {
                "text": self.next_text,
                "intent": "추가 확인",
                "jd_ref": "jd:E01",
                "resume_ref": "resume:R1",
            },
        }
        content = json.dumps(value, ensure_ascii=False)
        return result.model_copy(
            update={
                "value": value,
                "content": content,
                "raw_response": {"message": {"content": content}},
            }
        )


@pytest.mark.parametrize(
    "repeated",
    [
        "선택한 근거를 설명해 주세요.",
        " 선택한   근거를\n설명해 주세요？ ",
        "“선택한 근거를 설명해 주세요”",
    ],
)
def test_repeated_question_retains_answer_and_recovers_without_duplicates(
    repeated: str,
) -> None:
    async def run() -> None:
        manager, model = (
            InterviewSessions(retry_delay=0),
            RepeatedQuestionModel(repeated),
        )
        created = manager.create(profile(), body(max_regular=3, max_followups=0), model)
        ident = created.interview_id
        first = await settled(manager, ident)
        assert first.current_question is not None
        answer = AnswerSubmit(
            submission_id="repeat-probe",
            question_id=first.current_question.question_id,
            text="합성 답변: 조건을 비교했습니다.",
            input_mode="manual",
        )
        manager.submit(ident, answer)
        rejected = await settled(manager, ident)
        assert rejected.last_error is not None
        assert rejected.last_error.code == "invalid_output"
        assert [
            a.model_dump(exclude={"received_at"}) for a in rejected.submitted_answers
        ] == [answer.model_dump()]
        assert len(rejected.questions) == 1 and not rejected.decisions
        assert (
            manager.export(ident)["model_calls"][-1]["response"]["value"][
                "next_question"
            ]["text"]
            == repeated
        )
        # Only the rejection feedback changes the retry input.
        first_request, retry_request = model.requests[-2:]
        first_payload, retry_payload = (
            json.loads(request.request.messages[-1].content)
            for request in (first_request, retry_request)
        )
        assert "q1" in retry_payload["task"].pop("retry_feedback")
        # An original decision can end early; a duplicate repair replaces
        # the already proposed question in its existing slot.
        raw_value = manager.export(ident)["model_calls"][-1]["response"]["value"]
        ended = {**raw_value, "next_question": None}
        assert Draft202012Validator(first_request.request.format).is_valid(ended)
        assert not Draft202012Validator(retry_request.request.format).is_valid(ended)
        assert first_payload == retry_payload
        assert first_payload["task"]["latest_answer"] == answer.text
        model.next_text = "어떤 실패 조건을 확인했나요?"
        manager.retry(ident)
        recovered = await settled(manager, ident)
        assert recovered.last_error is None
        assert len(recovered.questions) == 2 and len(recovered.decisions) == 1
        assert recovered.submitted_answers == rejected.submitted_answers
        # Reject a repeat of the oldest question, not just the active question.
        model.next_text = repeated
        manager.submit(
            ident,
            AnswerSubmit(
                submission_id="repeat-oldest",
                question_id="q2",
                text="합성 답변: 실패 조건을 기록했습니다.",
                input_mode="manual",
            ),
        )
        rejected_oldest = await settled(manager, ident)
        assert rejected_oldest.last_error is not None
        assert (
            len(rejected_oldest.questions) == 2 and len(rejected_oldest.decisions) == 1
        )
        await manager.close()

    asyncio.run(run())
