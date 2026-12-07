"""Endpoint multipart para turnos push-to-talk."""

import base64
import logging
import wave
from collections.abc import AsyncGenerator
from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from tutor.application.speech_ports import SpeechSynthesisGateway
from tutor.application.voice_turn_use_cases import ProcessVoiceTurn
from tutor.config.settings import get_settings
from tutor.infrastructure.database import get_session as get_database_session
from tutor.infrastructure.gemini.gateway import GeminiGateway
from tutor.infrastructure.gemini.tts import GeminiSpeechSynthesisGateway
from tutor.infrastructure.kokoro_tts import KokoroSpeechSynthesisGateway
from tutor.infrastructure.repositories import SqlAlchemySessionRepository
from tutor.infrastructure.speech import TextFallbackSpeechGateway
from tutor.presentation.http.auth import AuthenticatedUser, current_user

router = APIRouter(prefix="/api/v1/sessions", tags=["voz"])
logger = logging.getLogger("tutor.voice")
SUPPORTED_MIME_TYPES = {"audio/webm", "audio/ogg", "audio/wav", "audio/m4a", "audio/mp4"}


def _normalize_audio_content_type(content_type: str | None) -> str | None:
    """Remove codec parameters and normalize common browser/container aliases."""
    if not content_type:
        return None
    media_type = content_type.split(";", 1)[0].strip().lower()
    if not media_type:
        return None
    return "audio/m4a" if media_type == "audio/mp4" else media_type


class OralExerciseResponse(BaseModel):
    objective: str
    expected_text: str
    next_step: str
    status: str


class VoiceTurnResponse(BaseModel):
    transcript: str
    fluency_feedback: str
    tutor_text: str
    audio: str | None = None
    content_type: str | None = Field(default=None, alias="audio_content_type")
    exercise: OralExerciseResponse | None = None

    model_config = {"populate_by_name": True}


async def analysis_gateway() -> AsyncGenerator[GeminiGateway, None]:
    adapter = GeminiGateway(get_settings())
    try:
        yield adapter
    finally:
        await adapter.close()


async def synthesis_gateway() -> AsyncGenerator[SpeechSynthesisGateway, None]:
    settings = get_settings()
    if settings.tts_provider.lower() == "kokoro":
        yield KokoroSpeechSynthesisGateway(settings)
        return
    if not settings.gemini_tts_model:
        yield TextFallbackSpeechGateway()
        return
    adapter = GeminiSpeechSynthesisGateway(settings)
    try:
        yield adapter
    finally:
        await adapter.close()


@router.post(
    "/{session_id}/voice-turns",
    response_model=VoiceTurnResponse,
    status_code=status.HTTP_200_OK,
)
async def voice_turn(
    session_id: UUID,
    audio: UploadFile = File(...),
    language: str | None = Query(default=None, min_length=1, max_length=20),
    user: AuthenticatedUser = Depends(current_user),
    database_session: AsyncSession = Depends(get_database_session),
    analysis: GeminiGateway = Depends(analysis_gateway),
    synthesis: SpeechSynthesisGateway = Depends(synthesis_gateway),
) -> VoiceTurnResponse:
    content_type = _normalize_audio_content_type(audio.content_type)
    logger.info(
        "voice_turn.received",
        extra={
            "session_id": str(session_id),
            "content_type": content_type or "missing",
            "declared_content_length": audio.headers.get("content-length", "unknown"),
            "language": language or "default",
        },
    )
    if content_type is None or content_type not in SUPPORTED_MIME_TYPES:
        logger.warning(
            "voice_turn.unsupported_content_type",
            extra={"session_id": str(session_id), "content_type": content_type or "missing"},
        )
        raise HTTPException(status_code=415, detail="Tipo de audio no soportado.")
    settings = get_settings()
    content_length = audio.headers.get("content-length")
    if (
        content_length is not None
        and content_length.isdigit()
        and int(content_length) > settings.speech_max_bytes
    ):
        raise HTTPException(status_code=413, detail="El audio supera el límite de 10 MiB.")
    data = await audio.read(settings.speech_max_bytes + 1)
    logger.info(
        "voice_turn.audio_read",
        extra={"session_id": str(session_id), "bytes": len(data), "content_type": content_type},
    )
    if len(data) > settings.speech_max_bytes:
        raise HTTPException(status_code=413, detail="El audio supera el límite de 10 MiB.")
    if not data:
        raise HTTPException(status_code=400, detail="El audio no puede estar vacío.")
    if content_type == "audio/wav":
        try:
            with wave.open(BytesIO(data)) as wav:
                duration = wav.getnframes() / wav.getframerate()
        except (EOFError, wave.Error, ZeroDivisionError):
            logger.warning("voice_turn.invalid_wav", extra={"session_id": str(session_id)})
            raise HTTPException(status_code=400, detail="El audio WAV no es válido.") from None
        logger.info(
            "voice_turn.wav_validated",
            extra={"session_id": str(session_id), "duration_seconds": round(duration, 3)},
        )
        if duration > settings.speech_max_seconds:
            raise HTTPException(status_code=413, detail="El audio supera el límite de 60 segundos.")
    logger.info("voice_turn.processing_started", extra={"session_id": str(session_id)})
    try:
        result = await ProcessVoiceTurn(
            SqlAlchemySessionRepository(database_session), analysis, synthesis, analysis
        ).execute(session_id, user.user_id, data, content_type, language)
    except LookupError as exc:
        logger.warning("voice_turn.session_not_found", extra={"session_id": str(session_id)})
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.exception("voice_turn.processing_failed", extra={"session_id": str(session_id)})
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    logger.info(
        "voice_turn.completed",
        extra={
            "session_id": str(session_id),
            "transcript_chars": len(result.transcript),
            "feedback_chars": len(result.fluency_feedback),
            "audio_present": result.audio is not None,
            "audio_bytes": len(result.audio.content) if result.audio else 0,
            "audio_content_type": result.audio.content_type if result.audio else "none",
        },
    )
    encoded = None
    result_type = None
    if result.audio is not None:
        encoded = base64.b64encode(result.audio.content).decode("ascii")
        result_type = result.audio.content_type
    return VoiceTurnResponse(
        transcript=result.transcript,
        fluency_feedback=result.fluency_feedback,
        tutor_text=result.tutor_text,
        audio=encoded,
        audio_content_type=result_type,
        exercise=(
            OralExerciseResponse(
                objective=result.oral_exercise.objective,
                expected_text=result.oral_exercise.expected_text,
                next_step=result.oral_exercise.next_step,
                status=result.oral_exercise.status.value,
            )
            if result.oral_exercise is not None
            else None
        ),
    )
