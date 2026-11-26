from typing import Protocol


class LLMProvider(Protocol):
    async def analyze(self, system: str, prompt: str, schema: dict) -> tuple[dict, dict]: ...
