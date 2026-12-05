import httpx
import pytest

from tutor.config.settings import Settings
from tutor.infrastructure.gemini.gateway import GeminiGateway


@pytest.mark.asyncio
async def test_gateway_parses_gemini_response() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Hello!"}]}}]},
        )
    )
    client = httpx.AsyncClient(transport=transport)
    gateway = GeminiGateway(Settings(gemini_api_key="test-key"), client)

    assert await gateway.generate_reply("prompt") == "Hello!"
    await client.aclose()


@pytest.mark.asyncio
async def test_gateway_retries_transient_failure() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503)
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Recovered"}]}}]},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    gateway = GeminiGateway(
        Settings(gemini_api_key="test-key", gemini_max_retries=1), client
    )

    assert await gateway.generate_reply("prompt") == "Recovered"
    assert attempts == 2
    await client.aclose()
