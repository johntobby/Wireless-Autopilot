from __future__ import annotations

from typing import Any

from app.ai.base import AIProvider
from app.analysis.ai_engineer import build_engineer_prompt


class AIEngineer:
    """
    Converts validated Wireless Autopilot results
    into a human-readable engineering diagnosis.
    """

    def __init__(self, provider: AIProvider) -> None:
        self.provider = provider

    def diagnose(self, result: dict[str, Any]) -> str:
        prompt = build_engineer_prompt(result)

        return self.provider.generate(prompt)