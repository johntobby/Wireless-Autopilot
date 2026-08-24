from __future__ import annotations

from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Common interface for any LLM provider."""

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """Generate a text response from a prompt."""
        raise NotImplementedError