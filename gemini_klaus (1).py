"""Gemini API bilan Herr Klaus Sprechen hamrohini bog'lovchi modul."""

from __future__ import annotations

import json
import os
from typing import Any, Optional

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


class GeminiKlausClient:
    """Erkin suhbat tarixi va nemischa xatolarni baholash bilan Gemini API orqali ishlaydi."""

    def __init__(self) -> None:
        self.default_api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
        self.model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self._default_client = (
            genai.Client(api_key=self.default_api_key)
            if (self.default_api_key and genai is not None)
            else None
        )

    def _get_client(self, api_key_override: str | None = None):
        if genai is None:
            return None
        if api_key_override:
            return genai.Client(api_key=api_key_override)
        return self._default_client

    @property
    def is_enabled(self) -> bool:
        return self._default_client is not None

    def generate_sprechen_turn(
        self,
        system_prompt: str,
        user_text: str,
        history: list[dict[str, str]],
        api_key_override: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Gemini'dan ham jonli javob, ham foydalanuvchi nemischa xato qilgan-qilmaganini
        JSON formatida oladi (bitta senariyga bog'lanmagan erkin suhbat).
        """
        client = self._get_client(api_key_override)
        if client is None or types is None:
            return None

        history_lines = []
        for item in history[-10:]:
            role_label = "Foydalanuvchi" if item["role"] == "user" else "Herr Klaus"
            history_lines.append(f"{role_label}: {item['text']}")
        history_block = "\n".join(history_lines) if history_lines else "(Yangi suhbat boshlandi)"

        prompt_input = (
            f"Oldingi suhbat:\n{history_block}\n\n"
            f"Foydalanuvchining hozirgi gapi: {user_text}\n\n"
            "Faqat quyidagi JSON ko'rinishida javob qaytar:\n"
            '{"reply": "Herr Klausning jonli javobi (markdownsiz)", '
            '"has_german_mistake": true yoki false, '
            '"mistake_note": "xato bo\'lsa qisqa izoh, bo\'lmasa bo\'sh satr"}'
        )

        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt_input,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.85,
                    max_output_tokens=300,
                    response_mime_type="application/json",
                ),
            )
            raw = (response.text or "").strip()
            if not raw:
                return None
            data = json.loads(raw)
            reply = str(data.get("reply", "")).strip()
            if not reply:
                return None
            return {
                "reply": reply,
                "has_german_mistake": bool(data.get("has_german_mistake", False)),
                "mistake_note": str(data.get("mistake_note", "")).strip(),
            }
        except Exception:
            return None