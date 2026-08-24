from __future__ import annotations

import os

from dotenv import load_dotenv
from openai import OpenAI

from app.ai.base import AIProvider


class OpenAIProvider(AIProvider):
    """OpenAI implementation of the AI provider interface."""

    def __init__(self) -> None:
        load_dotenv()

        api_key = os.getenv("OPENAI_API_KEY")
        model = os.getenv(
            "OPENAI_MODEL",
            "gpt-5.6-luna",
        )

        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY is missing. "
                "Add it to your .env file."
            )

        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=prompt,
        )

        return response.output_text