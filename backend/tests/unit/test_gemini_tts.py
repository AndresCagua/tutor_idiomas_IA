import base64
import json

import httpx
import pytest

from tutor.config.settings import Settings
from tutor.infrastructure.gemini.tts import GeminiSpeechSynthesisGateway


@pytest.mark.asyncio
async def test_gemini_tts_posts_interactions_request_and_parses_audio() -> None:
    raw = b"RIFF-wave"
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["json"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "model_output": [
                    {
                        "type": "audio",
                        "mime_type": "audio/wav",
                        "data": base64.b64encode(raw).decode("ascii"),
                    }
                ],
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    gateway = GeminiSpeechSynthesisGateway(
        Settings(
            gemini_api_key="secret",
            gemini_tts_model="gemini-3.8-flash-tts",
            gemini_tts_voice="Kore",
        ),
        client,
    )

    result = await gateway.synthesize("Practice this sentence.")

    assert result is not None
    assert result.content == raw
    assert result.content_type == "audio/wav"
    assert seen["url"].endswith("/v1beta/interactions")
    assert seen["json"] == {
        "model": "gemini-3.8-flash-tts",
        "input": [
            {
                "type": "user_input",
                "content": [{"type": "text", "text": "Practice this sentence."}],
            }
        ],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": "Kore"}]},
    }
    await client.aclose()


@pytest.mark.asyncio
async def test_gemini_tts_parses_interactions_steps_audio() -> None:
    raw = b"RIFF-steps"
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                json={
                    "status": "completed",
                    "steps": [
                        {
                            "type": "model_output",
                            "content": [
                                {
                                    "type": "audio_output",
                                    "mime_type": "audio/wav",
                                    "data": base64.b64encode(raw).decode("ascii"),
                                }
                            ],
                        }
                    ],
                },
            )
        )
    )
    gateway = GeminiSpeechSynthesisGateway(
        Settings(gemini_api_key="secret", gemini_tts_model="gemini-3.8-flash-tts"), client
    )

    result = await gateway.synthesize("Hello")

    assert result is not None
    assert result.content == raw
    assert result.content_type == "audio/wav"
    await client.aclose()


@pytest.mark.asyncio
async def test_gemini_tts_rejects_invalid_audio_payload() -> None:
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={"status": "completed"})
        )
    )
    gateway = GeminiSpeechSynthesisGateway(
        Settings(gemini_api_key="secret", gemini_tts_model="gemini-3.8-flash-tts"), client
    )

    with pytest.raises(RuntimeError, match="no devolvió audio"):
        await gateway.synthesize("Hello")
    await client.aclose()
