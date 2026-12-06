"""Adaptador local de síntesis de voz con Kokoro."""

import asyncio
import importlib
from io import BytesIO
from typing import Any

from tutor.application.speech_ports import SpeechSynthesisGateway, SynthesizedSpeech
from tutor.config.settings import Settings


class KokoroSpeechSynthesisGateway(SpeechSynthesisGateway):
    """Genera WAV localmente sin API key ni servicio externo."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._pipeline: Any = None

    async def synthesize(self, text: str) -> SynthesizedSpeech | None:
        if not text.strip():
            return None
        return await asyncio.to_thread(self._synthesize_sync, text)

    def _synthesize_sync(self, text: str) -> SynthesizedSpeech | None:
        pipeline = self._get_pipeline()
        sf = importlib.import_module("soundfile")

        chunks = [audio for _, _, audio in pipeline(text, voice=self._settings.kokoro_voice)]
        if not chunks:
            return None
        output = BytesIO()
        sf.write(output, _join_audio(chunks), 24000, format="WAV", subtype="PCM_16")
        return SynthesizedSpeech(content=output.getvalue(), content_type="audio/wav")

    def _get_pipeline(self) -> Any:
        if self._pipeline is None:
            kokoro = importlib.import_module("kokoro")
            self._pipeline = kokoro.KPipeline(lang_code=self._settings.kokoro_language)
        return self._pipeline

    async def close(self) -> None:
        """Mantiene el modelo en memoria mientras vive el proceso."""


def _join_audio(chunks: list[Any]) -> Any:
    numpy = importlib.import_module("numpy")

    arrays = [
        chunk.numpy() if hasattr(chunk, "numpy") else numpy.asarray(chunk)
        for chunk in chunks
    ]
    return numpy.concatenate(arrays)
