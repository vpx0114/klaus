"""Gemini API bilan Herr Klaus Sprechen hamrohini bog'lovchi modul."""

from __future__ import annotations

import json
import os
import re
import sys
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

    @staticmethod
    def _parse_json_payload(raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
        return json.loads(cleaned)

    def generate_sprechen_turn(
        self,
        system_prompt: str,
        user_text: str,
        history: list[dict[str, str]],
        api_key_override: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Gemini'dan ham nemischa ('de'), ham o'zbekcha ('uz') jonli javobni va
        xato bor-yo'qligini JSON formatida oladi.
        """
        client = self._get_client(api_key_override)
        if client is None or types is None:
            return None

        history_lines = []
        for item in history[-10:]:
            role_label = "Talaba" if item["role"] == "user" else "Herr Klaus"
            history_lines.append(f"{role_label}: {item['text']}")
        history_block = "\n".join(history_lines) if history_lines else "(Yangi suhbat boshlandi)"

        prompt_input = (
            f"Oldingi suhbat:\n{history_block}\n\n"
            f"Talabaning hozirgi gapi: {user_text}\n\n"
            "Faqat quyidagi JSON ko'rinishida javob qaytar:\n"
            '{"de": "Herr Klausning sof nemischa jonli javobi (1-3 qisqa gap, markdownsiz)", '
            '"uz": "Herr Klausning xarakteriga mos o\'zbekcha reaksiya/tushuntirish/tarjima (1-3 qisqa gap, markdownsiz)", '
            '"has_german_mistake": true yoki false, '
            '"is_repeated_mistake": true yoki false, '
            '"mistake_note": "xato bo\'lsa qisqa o\'zbekcha izoh, bo\'lmasa bo\'sh satr"}'
        )

        config_kwargs: dict[str, Any] = {
            "system_instruction": system_prompt,
            "temperature": 0.95,
            "max_output_tokens": 600,
            "response_mime_type": "application/json",
        }
        if hasattr(types, "ThinkingConfig"):
            config_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)

        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt_input,
                config=types.GenerateContentConfig(**config_kwargs),
            )
            raw = (response.text or "").strip()
            if not raw:
                return None
            data = self._parse_json_payload(raw)
            de = str(data.get("de") or data.get("reply") or "").strip()
            uz = str(data.get("uz") or "").strip()
            if not de:
                return None
            return {
                "de": de,
                "uz": uz,
                "reply": de,
                "has_german_mistake": bool(data.get("has_german_mistake", False)),
                "is_repeated_mistake": bool(data.get("is_repeated_mistake", False)),
                "mistake_note": str(data.get("mistake_note", "")).strip(),
            }
        except Exception as exc:
            print(f"[GeminiKlausClient] error: {exc}", file=sys.stderr)
            return None