"""Puertos aislados para análisis y síntesis de voz."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SpeechAnalysis:
    transcript: str
    fluency_feedback: str
    next_step: str = ""


@dataclass(frozen=True, slots=True)
class SynthesizedSpeech:
    content: bytes
    content_type: str


class SpeechAnalysisGateway(Protocol):
    async def analyze(
        self, audio: bytes, content_type: str, language: str | None
    ) -> SpeechAnalysis: ...


class SpeechSynthesisGateway(Protocol):
    async def synthesize(self, text: str) -> SynthesizedSpeech | None: ...
