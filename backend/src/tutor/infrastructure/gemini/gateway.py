"""Gateway HTTP asíncrono para Gemini."""

import asyncio
from typing import Any

import httpx

from tutor.config.settings import Settings


class GeminiGateway:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        self._client = client or httpx.AsyncClient(timeout=settings.gemini_timeout_seconds)
        self._owns_client = client is None

    async def generate_reply(self, prompt: str) -> str:
        if not self._settings.gemini_api_key:
            raise RuntimeError("La integración con Gemini no está configurada.")

        url = (
            f"{self._settings.gemini_base_url.rstrip('/')}/v1beta/models/"
            f"{self._settings.gemini_model}:generateContent"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        attempts = max(1, self._settings.gemini_max_retries + 1)
        for attempt in range(attempts):
            try:
                response = await self._client.post(
                    url,
                    headers={"x-goog-api-key": self._settings.gemini_api_key},
                    json=payload,
                )
                if response.status_code in {429, 500, 502, 503, 504} and attempt + 1 < attempts:
                    await asyncio.sleep(0.1 * (attempt + 1))
                    continue
                response.raise_for_status()
                data: Any = response.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                if not isinstance(text, str) or not text.strip():
                    raise RuntimeError("Gemini devolvió una respuesta vacía.")
                return text.strip()
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
                if attempt + 1 >= attempts:
                    raise RuntimeError("Gemini no está disponible.") from exc
        raise RuntimeError("Gemini no está disponible.")

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
