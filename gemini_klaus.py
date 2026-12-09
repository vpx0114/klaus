"""Gemini API bilan Herr Klaus miyasini bog'lovchi modul."""

from __future__ import annotations

import os
from typing import Optional

try:
    from google import genai
    from google.genai import types
except ImportError:  # google-genai o'rnatilmagan bo'lsa ham server ishlayveradi
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


class GeminiKlausClient:
    """GEMINI_API_KEY mavjud bo'lganda Herr Klaus javoblarini Gemini API orqali generatsiya qiladi."""

    def __init__(self) -> None:
        self.api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
        self.model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self._client = (
            genai.Client(api_key=self.api_key)
            if (self.api_key and genai is not None)
            else None
        )

    @property
    def is_enabled(self) -> bool:
        return self._client is not None

    def generate_reply(
        self,
        system_prompt: str,
        user_text: str,
        expected_answer: str | None = None,
    ) -> str | None:
        if self._client is None or types is None:
            return None

        context_line = user_text
        if expected_answer:
            context_line = (
                f"Foydalanuvchi javobi: '{user_text}'. "
                f"To'g'ri kutilgan javob: '{expected_answer}'."
            )

        try:
            response = self._client.models.generate_content(
                model=self.model,
                contents=context_line,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.85,
                    max_output_tokens=220,
                ),
            )
            text = (response.text or "").strip()
            return text or None
        except Exception:
            return None