from fastapi.testclient import TestClient

from tutor.main import app

client = TestClient(app)


def test_progress_requires_authentication() -> None:
    response = client.get("/api/v1/progress")

    assert response.status_code == 401
    assert response.json() == {
        "error": {"code": "http_error", "message": "Autenticación requerida."}
    }


def test_progress_exposes_request_id_without_sensitive_payload() -> None:
    response = client.get("/api/v1/progress", headers={"X-Request-ID": "not-a-uuid"})

    assert response.status_code == 401
    request_id = response.headers["X-Request-ID"]
    assert request_id != "not-a-uuid"
    assert len(request_id) == 36
    assert "prompt" not in response.text.lower()
