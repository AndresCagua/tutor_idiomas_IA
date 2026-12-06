"""Caso de uso para un turno de voz push-to-talk."""

from dataclasses import dataclass
from uuid import UUID

from tutor.application.ports import SessionRepository
from tutor.application.speech_ports import (
    SpeechAnalysisGateway,
    SpeechSynthesisGateway,
    SynthesizedSpeech,
)
from tutor.domain.entities import MessageRole, PracticeMessage


@dataclass(frozen=True, slots=True)
class VoiceTurnResult:
    transcript: str
    fluency_feedback: str
    tutor_text: str
    audio: SynthesizedSpeech | None


class ProcessVoiceTurn:
    def __init__(
        self,
        repository: SessionRepository,
        analysis_gateway: SpeechAnalysisGateway,
        synthesis_gateway: SpeechSynthesisGateway,
    ) -> None:
        self._repository = repository
        self._analysis = analysis_gateway
        self._synthesis = synthesis_gateway

    async def execute(
        self,
        session_id: UUID,
        owner_id: str,
        audio: bytes,
        content_type: str,
        language: str | None,
    ) -> VoiceTurnResult:
        session = await self._repository.get(session_id, owner_id)
        if session is None:
            raise LookupError("La sesión no existe.")
        analysis = await self._analysis.analyze(audio, content_type, language)
        if not analysis.transcript.strip() or not analysis.fluency_feedback.strip():
            raise RuntimeError("El proveedor no devolvió un análisis completo.")
        tutor_text = (
            "I heard: " + analysis.transcript.strip() + "\n\n" +
            "Fluency feedback: " + analysis.fluency_feedback.strip()
        )
        session.add_message(
            PracticeMessage(
                content=analysis.transcript.strip(), role=MessageRole.STUDENT
            )
        )
        session.add_message(
            PracticeMessage(content=tutor_text, role=MessageRole.TUTOR)
        )
        await self._repository.save(session, owner_id)
        try:
            synthesized = await self._synthesis.synthesize(tutor_text)
        except RuntimeError:
            # Voice synthesis is an enhancement; textual tutor output remains valid.
            synthesized = None
        return VoiceTurnResult(
            transcript=analysis.transcript.strip(),
            fluency_feedback=analysis.fluency_feedback.strip(),
            tutor_text=tutor_text,
            audio=synthesized,
        )
