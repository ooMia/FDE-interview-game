"""Real HTTP/Gateway/schema/loop regression for invented evidence and truncation."""

import asyncio
import json
from typing import Any, Literal

import httpx
import pytest
from test_interview_sessions import profile

from server.api.interviews import get_sessions
from server.api.profiles import get_profiles
from server.interview_sessions import InterviewSessions
from server.main import app
from server.ollama_gateway import OllamaGateway, get_ollama_gateway
from server.settings import get_settings

pytestmark = pytest.mark.integration
Fault = Literal["unknown_id", "literal_paraphrase", "truncated"]


class Provider:
    def __init__(self, broken: bool, fault: Fault) -> None:
        self.broken = broken
        self.fault = fault
        self.requests: list[dict[str, Any]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        self.requests.append(payload)
        task = json.loads(payload["messages"][-1]["content"])["task"]
        opening = task["operation"] == "opening"
        value = (
            {
                "text": "통합 방식의 선택 이유를 설명해 주세요.",
                "intent": "판단 근거 확인",
                "jd_ref": "jd:E01",
                "resume_ref": "resume:R1",
            }
            if opening
            else {
                "action": "transition",
                "answer_ref": "answer:A1",
                "observation": "대안을 비교했다고 설명했습니다.",
                "unknowns": "운영 효과는 미확인입니다.",
                "reason": "이 주제를 마칩니다.",
                "basis_ids": ["jd:E01", "resume:R1"],
                "next_question": None,
            }
        )
        if self.broken and self.fault == "unknown_id":
            value["resume_ref" if opening else "answer_ref"] = "invented:missing"
        if self.broken and self.fault == "literal_paraphrase":
            if opening:
                value = {
                    "text": "질문",
                    "intent": "의도",
                    "bases": [{"kind": "resume", "ref": "원문에 없는 요약"}],
                }
            else:
                value["answer_ref"] = "답변을 임의로 요약한 문구"
        return httpx.Response(
            200,
            json={
                "model": "synthetic",
                "done": True,
                "done_reason": "length"
                if self.broken and self.fault == "truncated"
                else "stop",
                "message": {"role": "assistant", "content": json.dumps(value)},
            },
        )


@pytest.mark.parametrize("stage", ["opening", "answer"])
@pytest.mark.parametrize("fault", ["unknown_id", "literal_paraphrase", "truncated"])
def test_provider_contract_failure_preserves_the_exact_operation_for_retry(
    stage: str, fault: Fault
) -> None:
    async def run() -> None:
        provider = Provider(stage == "opening", fault)

        gateway = OllamaGateway(
            get_settings(),
            resolver=lambda: "http://synthetic",
            transport=httpx.MockTransport(provider),
        )
        manager = InterviewSessions(retry_delay=0)
        old = app.dependency_overrides.copy()
        app.dependency_overrides.update(
            {
                get_sessions: lambda: manager,
                get_profiles: lambda: [profile()],
                get_ollama_gateway: lambda: gateway,
            }
        )

        async def settled(ident: str) -> dict[str, Any]:
            async with asyncio.timeout(5):
                while True:
                    value = manager.get(ident).model_dump(mode="json")
                    if value["status"] != "generating":
                        return value
                    await asyncio.sleep(0.01)

        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                source = "  합성💡 이력서\r\n원문 공백을 유지합니다.  "
                created = await client.post(
                    "/api/interviews",
                    json={
                        "creation_id": "boundary-regression",
                        "profile_id": profile().profile_id,
                        "materials_text": source,
                        "config": {"model": "synthetic"},
                        "max_regular": 1,
                        "max_followups": 0,
                    },
                )
                assert created.status_code == 202
                ident = created.json()["interview_id"]
                base = f"/api/interviews/{ident}"
                current = await settled(ident)
                original = "  비용💡을 비교했습니다.\r\n운영 검증은 하지 않았습니다.  "
                submission = None
                if stage == "answer":
                    assert current["current_question"]
                    provider.broken = True
                    submission = {
                        "submission_id": "original-answer",
                        "question_id": current["current_question"]["question_id"],
                        "text": original,
                        "input_mode": "manual",
                    }
                    assert (
                        await client.post(base + "/answers", json=submission)
                    ).status_code == 202
                    current = await settled(ident)
                assert current["status"] == "ready"
                assert current["last_error"]["code"] == "invalid_output"
                assert current["last_error"]["retryable"] is True
                exported = (await client.get(base + "/export")).json()
                assert exported["materials_text"] == source
                assert exported["snapshot"]["questions"] == (
                    [] if stage == "opening" else current["questions"]
                )
                assert all(
                    call["outcome"] == "error" for call in exported["model_calls"][-2:]
                )
                if submission:
                    assert current["submitted_answers"][0]["text"] == original
                    assert len(current["submitted_answers"]) == 1
                    assert (
                        await client.post(base + "/answers", json=submission)
                    ).status_code == 202
                provider.broken = False
                accepted = await client.post(base + "/retry")
                assert accepted.status_code == 202
                assert accepted.json()["interview_id"] == ident
                current = await settled(ident)
                assert current["last_error"] is None
                if stage == "opening":
                    assert current["current_question"]
                    assert current["current_question"]["bases"][1]["ref"] in source
                    assert len(current["questions"]) == 1
                    assert len(provider.requests) == 3
                else:
                    result = (await client.get(base + "/result")).json()
                    assert (
                        len(result["decisions"])
                        == len(result["submitted_answers"])
                        == 1
                    )
                    assert result["decisions"][0]["observed_quote"] in original
                    assert result["submitted_answers"][0]["text"] == original
                    assert len(provider.requests) == 4
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(old)
            await manager.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "decision,field",
    [(False, "text"), (False, "intent"), (True, "observation"), (True, "reason")],
)
def test_generation_schema_rejects_whitespace_that_the_loop_would_reject(
    decision: bool,
    field: str,
) -> None:
    from jsonschema import Draft202012Validator

    from server.interview_sources import source_catalog, wire_model

    catalog = source_catalog(profile(), "합성 이력서", "합성 답변")
    value: dict[str, Any] = (
        {
            "text": "질문",
            "intent": "의도",
            "jd_ref": "jd:E01",
            "resume_ref": "resume:R1",
        }
        if not decision
        else {
            "action": "transition",
            "answer_ref": "answer:A1",
            "observation": "관찰",
            "unknowns": "",
            "reason": "이유",
            "basis_ids": ["jd:E01"],
            "next_question": None,
        }
    )
    value[field] = " \n\t "
    schema = wire_model(catalog, decision=decision).model_json_schema()
    assert not Draft202012Validator(schema).is_valid(value)
