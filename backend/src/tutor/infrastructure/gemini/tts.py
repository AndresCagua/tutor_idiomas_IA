"""Gemini Interactions API adapter for speech synthesis."""

import base64
from typing import Any

import httpx

from tutor.application.speech_ports import SpeechSynthesisGateway, SynthesizedSpeech
from tutor.config.settings import Settings


class GeminiSpeechSynthesisGateway(SpeechSynthesisGateway):
    """Synthesizes tutor text without exposing provider credentials to clients."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        self._client = client or httpx.AsyncClient(timeout=settings.gemini_timeout_seconds)
        self._owns_client = client is None

    async def synthesize(self, text: str) -> SynthesizedSpeech | None:
        if not self._settings.gemini_api_key or not self._settings.gemini_tts_model:
            return None
        url = f"{self._settings.gemini_base_url.rstrip('/')}/v1beta/interactions"
        payload = {
            "model": self._settings.gemini_tts_model,
            "input": [
                {
                    "type": "user_input",
                    "content": [{"type": "text", "text": text}],
                }
            ],
            "response_format": {"type": "audio"},
            "generation_config": {
                "speech_config": [{"voice": self._settings.gemini_tts_voice}]
            },
        }
        try:
            response = await self._client.post(
                url,
                headers={"x-goog-api-key": self._settings.gemini_api_key},
                json=payload,
            )
            response.raise_for_status()
            data: Any = response.json()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Gemini TTS rechazó la solicitud (HTTP {exc.response.status_code})."
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError("Gemini TTS no está disponible.") from exc
        except ValueError as exc:
            raise RuntimeError("Gemini TTS devolvió JSON inválido.") from exc

        audio = _extract_audio(data)
        if audio is None:
            raise RuntimeError("Gemini TTS no devolvió audio.")
        return audio

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()


def _extract_audio(value: Any, audio_context: bool = False) -> SynthesizedSpeech | None:
    """Extract only explicitly audio-shaped base64 data from API response variants."""
    if isinstance(value, dict):
        kind = value.get("type") or value.get("kind")
        mime = value.get("mime_type") or value.get("content_type") or value.get("media_type")
        for key in ("data", "audio_data", "bytes", "base64"):
            encoded = value.get(key)
            if isinstance(encoded, str) and (
                kind == "audio"
                or audio_context
                or "audio" in key
                or (isinstance(mime, str) and mime.startswith("audio/"))
            ):
                try:
                    content = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError):
                    return None
                if content:
                    return SynthesizedSpeech(content=content, content_type=mime or "audio/wav")
        for key, child in value.items():
            found = _extract_audio(
                child,
                audio_context or key in {"audio", "model_output", "steps", "content"},
            )
            if found is not None:
                return found
    elif isinstance(value, list):
        for child in value:
            found = _extract_audio(child, audio_context)
            if found is not None:
                return found
    return None
