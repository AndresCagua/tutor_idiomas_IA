"""Gateway HTTP asíncrono para Gemini."""

import asyncio
import base64
import json
from typing import Any

import httpx

from tutor.application.speech_ports import SpeechAnalysis
from tutor.config.settings import Settings

_TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}


class GeminiGateway:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        self._client = client or httpx.AsyncClient(timeout=settings.gemini_timeout_seconds)
        self._owns_client = client is None

    async def analyze(
        self, audio: bytes, content_type: str, language: str | None
    ) -> SpeechAnalysis:
        prompt = (
            "Transcribe this learner audio and assess fluency. Return only valid JSON with "
            'keys "transcript" and "fluency_feedback". Do not claim phonetic detail. '
            f"Language hint: {language or 'infer the language'}."
        )
        data = await self._generate(
            [
                {"text": prompt},
                {
                    "inline_data": {
                        "mime_type": content_type,
                        "data": base64.b64encode(audio).decode(),
                    }
                },
            ]
        )
        try:
            parsed = json.loads(data)
            transcript = parsed["transcript"]
            feedback = parsed["fluency_feedback"]
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise RuntimeError("Gemini devolvió un análisis inválido.") from exc
        if not isinstance(transcript, str) or not isinstance(feedback, str):
            raise RuntimeError("Gemini devolvió un análisis inválido.")
        return SpeechAnalysis(transcript=transcript.strip(), fluency_feedback=feedback.strip())

    async def generate_reply(self, prompt: str) -> str:
        return await self._generate([{"text": prompt}])

    async def _generate(self, parts: list[dict[str, Any]]) -> str:
        if not self._settings.gemini_api_key:
            raise RuntimeError("La integración con Gemini no está configurada.")

        url = (
            f"{self._settings.gemini_base_url.rstrip('/')}/v1beta/models/"
            f"{self._settings.gemini_model}:generateContent"
        )
        payload = {"contents": [{"parts": parts}]}
        attempts = max(1, self._settings.gemini_max_retries + 1)
        for attempt in range(attempts):
            try:
                response = await self._client.post(
                    url,
                    headers={"x-goog-api-key": self._settings.gemini_api_key},
                    json=payload,
                )
                response.raise_for_status()
                data: Any = response.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                if not isinstance(text, str) or not text.strip():
                    raise RuntimeError("Gemini devolvió una respuesta vacía.")
                return text.strip()
            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                if code in _TRANSIENT_STATUS_CODES and attempt + 1 < attempts:
                    await asyncio.sleep(0.1 * (attempt + 1))
                    continue
                raise RuntimeError("Gemini rechazó la solicitud.") from exc
            except httpx.RequestError as exc:
                if attempt + 1 < attempts:
                    await asyncio.sleep(0.1 * (attempt + 1))
                    continue
                raise RuntimeError("Gemini no está disponible.") from exc
            except (KeyError, IndexError, TypeError, ValueError) as exc:
                raise RuntimeError("Gemini devolvió una respuesta inválida.") from exc
        raise RuntimeError("Gemini no está disponible.")

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
