import asyncio
import io
import wave

import pytest

from tutor.config.settings import Settings
from tutor.infrastructure import kokoro_tts
from tutor.infrastructure.kokoro_tts import KokoroSpeechSynthesisGateway


class FakeNumpy:
    @staticmethod
    def asarray(value: object) -> object:
        return value

    @staticmethod
    def concatenate(values: list[bytes]) -> bytes:
        return b"".join(values)


class FakeSoundFile:
    @staticmethod
    def write(
        output: io.BytesIO, data: bytes, sample_rate: int, *, format: str, subtype: str
    ) -> None:
        assert data == b"audio-1audio-2"
        assert sample_rate == 24000
        assert format == "WAV"
        assert subtype == "PCM_16"
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"\x00\x00")


class FakeKPipeline:
    def __init__(self, *, lang_code: str) -> None:
        assert lang_code == "a"
        self.calls = 0

    def __call__(self, text: str, *, voice: str):
        assert text == "Practice this sentence."
        assert voice == "af_heart"
        self.calls += 1
        return iter([(None, None, b"audio-1"), (None, None, b"audio-2")])


class FakeKokoro:
    KPipeline = FakeKPipeline


def test_kokoro_synthesizes_wav_and_loads_pipeline_lazily(monkeypatch) -> None:
    modules = {
        "kokoro": FakeKokoro,
        "soundfile": FakeSoundFile,
        "numpy": FakeNumpy,
    }
    monkeypatch.setattr(kokoro_tts.importlib, "import_module", modules.__getitem__)
    gateway = KokoroSpeechSynthesisGateway(Settings())

    result = asyncio.run(gateway.synthesize("Practice this sentence."))

    assert result is not None
    assert result.content_type == "audio/wav"
    with wave.open(io.BytesIO(result.content), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 24000
        assert wav.getnframes() == 1
    assert isinstance(gateway._pipeline, FakeKPipeline)
    second_gateway = KokoroSpeechSynthesisGateway(Settings())
    assert second_gateway._get_pipeline() is gateway._pipeline


def test_kokoro_returns_none_for_blank_text() -> None:
    gateway = KokoroSpeechSynthesisGateway(Settings())

    assert asyncio.run(gateway.synthesize("  \n")) is None
    assert gateway._pipeline is None


def test_kokoro_normalizes_provider_errors() -> None:
    gateway = KokoroSpeechSynthesisGateway(Settings())
    gateway._get_pipeline = lambda: (_ for _ in ()).throw(ImportError("missing"))

    with pytest.raises(RuntimeError, match="No se pudo sintetizar"):
        asyncio.run(gateway.synthesize("hello"))
