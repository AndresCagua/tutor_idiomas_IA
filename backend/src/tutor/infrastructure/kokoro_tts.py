"""Adaptador local de síntesis de voz con Kokoro."""

import asyncio
import importlib
import logging
import threading
from io import BytesIO
from typing import Any

from tutor.application.speech_ports import SpeechSynthesisGateway, SynthesizedSpeech
from tutor.config.settings import Settings

logger = logging.getLogger("tutor.voice.kokoro")
_PIPELINES: dict[str, Any] = {}
_PIPELINE_LOCK = threading.Lock()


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
        try:
            pipeline = self._get_pipeline()
            sf = importlib.import_module("soundfile")

            logger.info(
                "kokoro.synthesis_started",
                extra={"text_chars": len(text), "voice": self._settings.kokoro_voice},
            )
            chunks = [audio for _, _, audio in pipeline(text, voice=self._settings.kokoro_voice)]
            if not chunks:
                logger.warning("kokoro.no_audio_chunks")
                return None
            output = BytesIO()
            sf.write(output, _join_audio(chunks), 24000, format="WAV", subtype="PCM_16")
            result = SynthesizedSpeech(content=output.getvalue(), content_type="audio/wav")
            logger.info(
                "kokoro.synthesis_completed",
                extra={"audio_bytes": len(result.content), "chunks": len(chunks)},
            )
            return result
        except Exception as exc:
            logger.exception("kokoro.synthesis_failed")
            raise RuntimeError("No se pudo sintetizar el audio con Kokoro.") from exc

    def _get_pipeline(self) -> Any:
        if self._pipeline is None:
            language = self._settings.kokoro_language
            with _PIPELINE_LOCK:
                self._pipeline = _PIPELINES.get(language)
                if self._pipeline is None:
                    logger.info("kokoro.pipeline_loading", extra={"language": language})
                    kokoro = importlib.import_module("kokoro")
                    self._pipeline = kokoro.KPipeline(lang_code=language)
                    _PIPELINES[language] = self._pipeline
                    logger.info("kokoro.pipeline_ready")
        return self._pipeline

    async def close(self) -> None:
        """Mantiene el modelo en memoria mientras vive el proceso."""


def _join_audio(chunks: list[Any]) -> Any:
    numpy = importlib.import_module("numpy")

    arrays = [
        chunk.numpy() if hasattr(chunk, "numpy") else numpy.asarray(chunk) for chunk in chunks
    ]
    return numpy.concatenate(arrays)
