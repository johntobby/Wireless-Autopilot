from __future__ import annotations

import ollama

from app.ai.base import AIProvider


class OllamaProvider(AIProvider):
    """Local Ollama implementation of the AI provider."""

    def __init__(self, model: str = "qwen3:0.6b") -> None:
        self.model = model

    def generate(self, prompt: str) -> str:
        response = ollama.chat(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        )

        return response["message"]["content"]