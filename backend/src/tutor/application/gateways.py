"""Puertos para servicios externos de IA."""

from typing import Protocol


class LanguageModelGateway(Protocol):
    async def generate_reply(self, prompt: str) -> str: ...
