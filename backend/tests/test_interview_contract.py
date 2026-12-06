import os

from fastapi.testclient import TestClient

from tutor.config.settings import get_settings
from tutor.main import app
from tutor.presentation.http import interview


class Gateway:
    async def generate_reply(self, prompt: str) -> str:
        if '"score"' in prompt:
            return '{"score":90,"feedback":"Good.","checklist_results":[true]}'
        return (
            '{"role":"backend","level":"B2","title":"API design",'
            '"prompt":"Design an API.","checklist":["trade-offs"]}'
        )


def test_interview_requires_authentication_and_bounds_input() -> None:
    client = TestClient(app)
    response = client.post("/api/v1/interviews/scenarios", json={"role": "", "level": "B2"})
    assert response.status_code == 401


def test_interview_evaluation_is_scoped_to_owner() -> None:
    os.environ["TUTOR_ACCESS_TOKENS"] = "token-a=user-a,token-b=user-b"
    get_settings.cache_clear()
    app.dependency_overrides[interview.gateway] = lambda: Gateway()
    try:
        client = TestClient(app)
        created = client.post(
            "/api/v1/interviews/scenarios",
            headers={"Authorization": "Bearer token-a"},
            json={"role": "backend", "level": "B2"},
        )
        assert created.status_code == 201
        scenario_id = created.json()["id"]
        foreign = client.post(
            f"/api/v1/interviews/scenarios/{scenario_id}/answers",
            headers={"Authorization": "Bearer token-b"},
            json={"answer": "My answer"},
        )
        assert foreign.status_code == 404
    finally:
        app.dependency_overrides.pop(interview.gateway, None)
        os.environ.pop("TUTOR_ACCESS_TOKENS", None)
        get_settings.cache_clear()
