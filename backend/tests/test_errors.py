from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from tutor.main import app

client = TestClient(app)


class TextPayload(BaseModel):
    name: str


@app.post("/test-validation")
async def endpoint_validation(payload: TextPayload) -> TextPayload:
    return payload


def test_http_errors_use_the_common_envelope_and_preserve_allow_header() -> None:
    not_found = client.get("/does-not-exist")
    method_not_allowed = client.post("/health")

    assert not_found.status_code == 404
    assert not_found.json() == {"error": {"code": "http_error", "message": "Not Found"}}
    assert method_not_allowed.status_code == 405
    assert method_not_allowed.headers["allow"] == "GET"
    assert method_not_allowed.json() == {
        "error": {"code": "http_error", "message": "Method Not Allowed"}
    }


def test_validation_error_converts_nan_to_json_null() -> None:
    response = client.post(
        "/test-validation",
        content='{"name": NaN}',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["input"] is None


def test_unexpected_http_exception_handler_remains_available() -> None:
    @app.get("/test-http-exception")
    async def endpoint_http_exception() -> None:
        raise HTTPException(status_code=418, detail="No disponible", headers={"X-Test": "ok"})

    response = client.get("/test-http-exception")

    assert response.status_code == 418
    assert response.headers["x-test"] == "ok"
    assert response.json() == {"error": {"code": "http_error", "message": "No disponible"}}
