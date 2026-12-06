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


class CountingGateway(Gateway):
    def __init__(self) -> None:
        self.calls = 0

    async def generate_reply(self, prompt: str) -> str:
        self.calls += 1
        return await super().generate_reply(prompt)


def test_interview_requires_authentication_and_bounds_input() -> None:
    client = TestClient(app)
    response = client.post("/api/v1/interviews/scenarios", json={"role": "", "level": "B2"})
    assert response.status_code == 401


def test_interview_evaluation_replays_consecutively_after_scenario_deletion() -> None:
    os.environ["TUTOR_ACCESS_TOKENS"] = "token-a=user-a"
    get_settings.cache_clear()
    app.dependency_overrides[interview.gateway] = lambda: Gateway()
    try:
        client = TestClient(app)
        created = client.post(
            "/api/v1/interviews/scenarios",
            headers={"Authorization": "Bearer token-a"},
            json={"role": "backend", "level": "B2"},
        )
        scenario_id = created.json()["id"]
        headers = {"Authorization": "Bearer token-a"}
        first = client.post(
            f"/api/v1/interviews/scenarios/{scenario_id}/answers",
            headers=headers,
            json={"answer": "My answer"},
        )
        second = client.post(
            f"/api/v1/interviews/scenarios/{scenario_id}/answers",
            headers=headers,
            json={"answer": "A different answer"},
        )
        assert first.status_code == 200
        assert second.status_code == 200
        assert second.json() == first.json()
    finally:
        app.dependency_overrides.pop(interview.gateway, None)
        os.environ.pop("TUTOR_ACCESS_TOKENS", None)
        get_settings.cache_clear()


def test_interview_rejects_backend_instance_before_generation() -> None:
    os.environ["TUTOR_ACCESS_TOKENS"] = "token-instance=user-instance"
    get_settings.cache_clear()
    gateway = CountingGateway()
    app.dependency_overrides[interview.gateway] = lambda: gateway
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/interviews/scenarios",
            headers={
                "Authorization": "Bearer token-instance",
                "X-Backend-Instance": "stale-instance",
            },
            json={"role": "backend", "level": "B2"},
        )
        assert response.status_code == 503
        assert gateway.calls == 0
    finally:
        app.dependency_overrides.pop(interview.gateway, None)
        os.environ.pop("TUTOR_ACCESS_TOKENS", None)
        get_settings.cache_clear()


def test_interview_limit_is_checked_before_generation() -> None:
    os.environ["TUTOR_ACCESS_TOKENS"] = "token-limit=user-limit"
    get_settings.cache_clear()
    gateway = CountingGateway()
    app.dependency_overrides[interview.gateway] = lambda: gateway
    try:
        client = TestClient(app)
        headers = {"Authorization": "Bearer token-limit"}
        for _ in range(20):
            response = client.post(
                "/api/v1/interviews/scenarios",
                headers=headers,
                json={"role": "backend", "level": "B2"},
            )
            assert response.status_code == 201
        response = client.post(
            "/api/v1/interviews/scenarios",
            headers=headers,
            json={"role": "backend", "level": "B2"},
        )
        assert response.status_code == 429
        assert gateway.calls == 20
    finally:
        app.dependency_overrides.pop(interview.gateway, None)
        os.environ.pop("TUTOR_ACCESS_TOKENS", None)
        get_settings.cache_clear()


def test_interview_scenarios_can_be_listed_and_abandoned_by_owner() -> None:
    os.environ["TUTOR_ACCESS_TOKENS"] = "token-list=user-list,token-other=user-other"
    get_settings.cache_clear()
    app.dependency_overrides[interview.gateway] = lambda: Gateway()
    try:
        client = TestClient(app)
        headers = {"Authorization": "Bearer token-list"}
        created = client.post(
            "/api/v1/interviews/scenarios", headers=headers,
            json={"role": "backend", "level": "B2"},
        )
        scenario_id = created.json()["id"]
        listed = client.get("/api/v1/interviews/scenarios", headers=headers)
        assert listed.status_code == 200
        assert [item["id"] for item in listed.json()] == [scenario_id]

        foreign = client.delete(
            f"/api/v1/interviews/scenarios/{scenario_id}",
            headers={"Authorization": "Bearer token-other"},
        )
        assert foreign.status_code == 404
        abandoned = client.delete(
            f"/api/v1/interviews/scenarios/{scenario_id}", headers=headers
        )
        assert abandoned.status_code == 204
        assert client.get("/api/v1/interviews/scenarios", headers=headers).json() == []
    finally:
        app.dependency_overrides.pop(interview.gateway, None)
        os.environ.pop("TUTOR_ACCESS_TOKENS", None)
        get_settings.cache_clear()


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
