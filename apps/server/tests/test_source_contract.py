"""Generation must exclude fabricated source references."""

import asyncio
import json
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from test_interview_sessions import Model, body, profile, settled

from server.interview_sessions import InterviewSessions
from server.ollama_types import ExperimentRequest, ExperimentResult

pytestmark = pytest.mark.unit


def test_generation_schema_cannot_accept_paraphrased_resume_reference() -> None:
    async def run() -> None:
        manager, model = InterviewSessions(), Model()
        created = manager.create(
            profile(),
            body().model_copy(update={"profile_id": profile().profile_id}),
            model,
        )
        await settled(manager, created.interview_id)
        request = model.requests[0].request
        assert request.truncate is False and request.shift is False
        catalog = json.loads(request.messages[1].content)["context"]["source_catalog"]
        assert all("ref" not in item for item in catalog.values())
        schema = request.format
        paraphrase = {
            "text": "합성 질문",
            "intent": "근거 확인",
            "bases": [
                {"kind": "jd", "ref": "E01"},
                {"kind": "resume", "ref": "존재하지 않는 이력서 요약"},
            ],
        }
        assert not Draft202012Validator(schema).is_valid(paraphrase)
        assert Draft202012Validator(schema).is_valid(
            {
                "text": "합성 질문",
                "intent": "근거 확인",
                "jd_ref": "jd:E01",
                "resume_ref": "resume:R1",
            }
        )
        await manager.close()

    asyncio.run(run())


class SourceIdModel(Model):
    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        self.requests.append(body)
        payload = json.loads(body.request.messages[-1].content)
        value: dict[str, Any]
        if payload["task"]["operation"] == "opening":
            value = {
                "text": "선택한 근거를 설명해 주세요.",
                "intent": "이해 확인",
                "jd_ref": "jd:E01",
                "resume_ref": "resume:R1",
            }
        else:
            value = {
                "action": "transition",
                "answer_ref": "answer:A1",
                "observation": "선택 근거를 설명했습니다.",
                "unknowns": "운영 검증은 미확인입니다.",
                "reason": "현재 주제를 마칩니다.",
                "basis_ids": ["jd:E01"],
                "next_question": None,
            }
        if "retry_feedback" in payload["task"]:
            value["next_question"] = {
                "text": "다음 검증 조건은 무엇인가요?",
                "intent": "검증 계획",
                "jd_ref": "jd:E01",
                "resume_ref": "resume:R1",
            }
        assert Draft202012Validator(body.request.format).is_valid(value)
        content = json.dumps(value, ensure_ascii=False)
        return ExperimentResult(
            request_id=body.request_id,
            value=value,
            content=content,
            raw_response={"message": {"content": content}},
        )


def test_ids_resolve_to_exact_original_and_raw_model_response_is_preserved() -> None:
    from server.api.contracts import AnswerSubmit
    from server.evaluation.runtime_review import read_runtime_export

    async def run() -> None:
        manager, model = InterviewSessions(), SourceIdModel()
        created = manager.create(
            profile(),
            body().model_copy(update={"profile_id": profile().profile_id}),
            model,
        )
        ready = await settled(manager, created.interview_id)
        assert ready.current_question
        assert ready.current_question.bases[1].ref == body().materials_text
        original = "  비용💡을 비교했습니다.\n운영 검증은 하지 않았습니다.  "
        manager.submit(
            created.interview_id,
            AnswerSubmit(
                submission_id="s",
                question_id=ready.current_question.question_id,
                text=original,
                input_mode="manual",
            ),
        )
        assert (await settled(manager, created.interview_id)).status == "completed"
        exported = manager.export(created.interview_id)
        decision = exported["result"]["decisions"][0]
        assert decision["observed_quote"] in original
        assert (
            exported["model_calls"][1]["response"]["value"]["answer_ref"] == "answer:A1"
        )
        read_runtime_export(json.dumps(exported, ensure_ascii=False))
        await manager.close()

    asyncio.run(run())
