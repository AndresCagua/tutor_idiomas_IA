"""Adaptadores de síntesis de voz; el fallback nunca persiste audio."""

from tutor.application.speech_ports import SpeechSynthesisGateway, SynthesizedSpeech


class TextFallbackSpeechGateway(SpeechSynthesisGateway):
    """Proveedor seguro por defecto: deja que el cliente use tutor_text."""

    async def synthesize(self, text: str) -> SynthesizedSpeech | None:
        return None
