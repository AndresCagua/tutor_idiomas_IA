"""Caso de uso para un turno de voz push-to-talk."""

import logging
from dataclasses import dataclass
from uuid import UUID

from tutor.application.gateways import LanguageModelGateway
from tutor.application.oral_exercise import exercise_prompt, parse_exercise
from tutor.application.ports import SessionRepository
from tutor.application.speech_ports import (
    SpeechAnalysisGateway,
    SpeechSynthesisGateway,
    SynthesizedSpeech,
)
from tutor.domain.entities import (
    MessageRole,
    OralAttempt,
    OralExercise,
    PracticeMessage,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class VoiceTurnResult:
    transcript: str
    fluency_feedback: str
    tutor_text: str
    audio: SynthesizedSpeech | None
    oral_exercise: OralExercise | None


class ProcessVoiceTurn:
    def __init__(
        self,
        repository: SessionRepository,
        analysis_gateway: SpeechAnalysisGateway,
        synthesis_gateway: SpeechSynthesisGateway,
        language_model_gateway: LanguageModelGateway | None = None,
    ) -> None:
        self._repository = repository
        self._analysis = analysis_gateway
        self._synthesis = synthesis_gateway
        self._language_model = language_model_gateway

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
        exercise = session.oral_exercise
        if exercise is not None and hasattr(self._analysis, "analyze_guided"):
            analysis = await self._analysis.analyze_guided(
                audio, content_type, language, exercise.expected_text
            )
        else:
            analysis = await self._analysis.analyze(audio, content_type, language)
        logger.info(
            "voice_turn.analysis_completed",
            extra={
                "content_type": content_type,
                "audio_bytes": len(audio),
                "transcript_chars": len(analysis.transcript),
                "feedback_chars": len(analysis.fluency_feedback),
                "guided": exercise is not None,
            },
        )
        if not analysis.transcript.strip() or not analysis.fluency_feedback.strip():
            raise RuntimeError("El proveedor no devolvió un análisis completo.")

        if exercise is None and self._language_model is not None:
            exercise = parse_exercise(
                await self._language_model.generate_reply(
                    exercise_prompt(analysis.transcript, session.goal.value, session.level)
                )
            )
            latest_session = await self._repository.get(session_id, owner_id)
            if latest_session is not None and latest_session.oral_exercise is not None:
                exercise = latest_session.oral_exercise
                next_step = analysis.next_step or "Repeat the exercise focusing on the feedback."
                exercise.add_attempt(
                    OralAttempt(
                        transcript=analysis.transcript.strip(),
                        feedback=analysis.fluency_feedback.strip(),
                        next_step=next_step,
                    )
                )
                exercise.next_step = next_step
                tutor_text = (
                    "Here is your speaking feedback:\n\n"
                    + analysis.fluency_feedback.strip()
                    + "\n\nNext step: "
                    + next_step
                )
            else:
                tutor_text = (
                    "Great. Let's practice this objective. Read the following paragraph aloud:\n\n"
                    + exercise.expected_text
                    + "\n\n"
                    + exercise.next_step
                    + "\n\nFluency feedback:\n"
                    + analysis.fluency_feedback.strip()
                )
        elif exercise is not None:
            next_step = analysis.next_step or "Repeat the exercise focusing on the feedback."
            exercise.add_attempt(
                OralAttempt(
                    transcript=analysis.transcript.strip(),
                    feedback=analysis.fluency_feedback.strip(),
                    next_step=next_step,
                )
            )
            exercise.next_step = next_step
            tutor_text = (
                "Here is your speaking feedback:\n\n"
                + analysis.fluency_feedback.strip()
                + "\n\nNext step: "
                + next_step
            )
        else:
            tutor_text = (
                "I heard: "
                + analysis.transcript.strip()
                + "\n\n"
                + "Fluency feedback: "
                + analysis.fluency_feedback.strip()
            )
        session.add_message(
            PracticeMessage(content=analysis.transcript.strip(), role=MessageRole.STUDENT)
        )
        session.add_message(PracticeMessage(content=tutor_text, role=MessageRole.TUTOR))
        session.oral_exercise = exercise
        await self._repository.save(session, owner_id)
        logger.info(
            "voice_turn.synthesis_started",
            extra={"provider": type(self._synthesis).__name__, "text_chars": len(tutor_text)},
        )
        try:
            synthesized = await self._synthesis.synthesize(tutor_text)
        except RuntimeError as exc:
            # Voice synthesis is an enhancement; textual tutor output remains valid.
            logger.warning("No se pudo sintetizar el feedback hablado: %s", exc)
            synthesized = None
        logger.info(
            "voice_turn.synthesis_completed",
            extra={
                "audio_present": synthesized is not None,
                "audio_bytes": len(synthesized.content) if synthesized else 0,
                "audio_content_type": synthesized.content_type if synthesized else "none",
            },
        )
        return VoiceTurnResult(
            transcript=analysis.transcript.strip(),
            fluency_feedback=analysis.fluency_feedback.strip(),
            tutor_text=tutor_text,
            audio=synthesized,
            oral_exercise=exercise,
        )
