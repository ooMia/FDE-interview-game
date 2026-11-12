"""Real interview routes with an injected model, including polling and export."""

import asyncio

import httpx
import pytest
from test_interview_sessions import Model, profile

from server.api.profiles import get_profiles
from server.interview_sessions import InterviewSessions
from server.ollama_gateway import get_ollama_gateway

pytestmark = pytest.mark.integration


def test_http_create_answer_reflect_export_and_missing_ids() -> None:
    async def scenario() -> None:
        from server.api.interviews import get_sessions
        from server.main import app

        model, manager = Model(), InterviewSessions()
        overrides = app.dependency_overrides.copy()
        app.dependency_overrides[get_profiles] = lambda: [profile()]
        app.dependency_overrides[get_ollama_gateway] = lambda: model
        app.dependency_overrides[get_sessions] = lambda: manager
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/api/interviews",
                    json={
                        "profile_id": profile().profile_id,
                        "creation_id": "create",
                        "materials_text": "합성 통합 경험",
                        "config": {"model": "synthetic"},
                        "pre_reflections": ["비용 선택 근거"],
                    },
                )
                assert response.status_code == 202
                listed = await client.get("/api/interviews")
                assert listed.status_code == 200
                assert (
                    listed.json()[0]["interview_id"] == response.json()["interview_id"]
                )
                ident = response.json()["interview_id"]
                base = f"/api/interviews/{ident}"
                ready = {}
                for _ in range(50):
                    ready = (await client.get(base)).json()
                    if ready["status"] != "generating":
                        break
                    await asyncio.sleep(0)
                answer = {
                    "question_id": ready["current_question"]["question_id"],
                    "submission_id": "answer",
                    "text": "비용 기준으로 선택했습니다.",
                    "input_mode": "manual",
                }
                accepted = await client.post(base + "/answers", json=answer)
                assert accepted.status_code == 202
                assert accepted.json()["submitted_answers"][0]["text"] == answer["text"]
                for _ in range(50):
                    done = (await client.get(base)).json()
                    if done["status"] != "generating":
                        break
                    await asyncio.sleep(0)
                result = (await client.get(base + "/result")).json()
                assert result["reflection_submitted"] is False
                assert result["score"] is None and result["feedback"] is None
                reflected = await client.post(base + "/reflections", json={"items": []})
                assert reflected.status_code == 200
                assert reflected.json()["reflection_submitted"] is True
                exported = await client.get(base + "/export")
                assert exported.status_code == 200
                assert exported.headers["content-type"].startswith("application/json")
                assert exported.json()["model_calls"]
                assert (await client.get("/api/interviews/missing")).status_code == 404
                assert (await client.post(base + "/interrupt")).json()[
                    "status"
                ] == "completed"
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(overrides)
            await manager.close()

    asyncio.run(scenario())
