from __future__ import annotations

from typing import Any

from app.ai.base import AIProvider
from app.ai.deterministic_provider import DeterministicProvider, DeterministicPredictiveProvider
from app.analysis.ai_engineer import build_engineer_prompt, build_predictive_prompt


def create_ai_provider(prefer_ollama: bool = True, ollama_model: str = "qwen3:0.6b") -> AIProvider:
    """
    Create an AI provider with graceful fallback.

    Tries Ollama first if preferred, falls back to deterministic provider
    if Ollama is unavailable (e.g., hosted deployment).
    """
    if prefer_ollama:
        try:
            from app.ai.ollama_provider import OllamaProvider
            provider = OllamaProvider(model=ollama_model)
            # Quick health check
            _ = provider.generate("ping")
            return provider
        except Exception:
            # Ollama unavailable - use deterministic fallback
            pass

    return DeterministicProvider()


def create_predictive_provider(prefer_ollama: bool = True, ollama_model: str = "qwen3:0.6b") -> AIProvider:
    """Create a provider for predictive analysis with fallback."""
    if prefer_ollama:
        try:
            from app.ai.ollama_provider import OllamaProvider
            provider = OllamaProvider(model=ollama_model)
            _ = provider.generate("ping")
            return provider
        except Exception:
            pass

    return DeterministicPredictiveProvider()


class AIEngineer:
    """
    Converts validated Wireless Autopilot results
    into a human-readable engineering diagnosis.
    """

    def __init__(self, provider: AIProvider | None = None) -> None:
        self.provider = provider or create_ai_provider()

    def diagnose(self, result: dict[str, Any]) -> str:
        prompt = build_engineer_prompt(result)

        return self.provider.generate(prompt)


class PredictiveEngineer:
    """
    Converts predictive analysis results into natural-language explanation.
    """

    def __init__(self, provider: AIProvider | None = None) -> None:
        self.provider = provider or create_predictive_provider()

    def explain(self, predictive_result: dict[str, Any]) -> str:
        prompt = build_predictive_prompt(predictive_result)

        return self.provider.generate(prompt)