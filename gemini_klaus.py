"""Gemini API bilan Herr Klaus Sprechen hamrohini bog'lovchi modul."""

from __future__ import annotations

import json
import os
import re
import struct
import sys
from typing import Any, Optional

from pydantic import BaseModel

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


class KlausTurnSchema(BaseModel):
    de: str
    uz: str
    has_german_mistake: bool = False
    is_repeated_mistake: bool = False
    mistake_note: str = ""


class GeminiKlausClient:
    """Erkin suhbat tarixi va nemischa xatolarni baholash bilan Gemini API orqali ishlaydi."""

    def __init__(self) -> None:
        self.default_api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
        self.model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.last_error: str = ""
        self._default_client = (
            genai.Client(api_key=self.default_api_key)
            if (self.default_api_key and genai is not None)
            else None
        )

    def _get_client(self, api_key_override: str | None = None):
        if genai is None:
            return None
        if api_key_override:
            return genai.Client(api_key=api_key_override.strip())
        return self._default_client

    @property
    def is_enabled(self) -> bool:
        return self._default_client is not None

    @staticmethod
    def _parse_json_payload(raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise

    def _build_contents(
        self,
        history: list[dict[str, str]],
        user_text: str,
        via_voice: bool = False,
    ) -> list[Any]:
        contents: list[Any] = []
        for item in history[-10:]:
            role = "user" if item.get("role") == "user" else "model"
            text = (item.get("text") or "").strip()
            if not text:
                continue
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=text)],
                )
            )

        turn_prefix = (
            "Talaba (mikrofon orqali og'zaki aytdi — tinish belgilari va bosh/kichik harfni tekshirma): "
            if via_voice
            else ""
        )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=f"{turn_prefix}{user_text}")],
            )
        )
        return contents

    def generate_sprechen_turn(
        self,
        system_prompt: str,
        user_text: str,
        history: list[dict[str, str]],
        api_key_override: str | None = None,
        via_voice: bool = False,
    ) -> dict[str, Any] | None:
        """
        Gemini'dan ham nemischa ('de'), ham o'zbekcha ('uz') jonli javobni va
        xato bor-yo'qligini qat'iy JSON schema formatida oladi.
        """
        self.last_error = ""
        client = self._get_client(api_key_override)
        if client is None or types is None:
            self.last_error = "GEMINI_API_KEY sozlanmagan yoki google-genai o'rnatilmagan"
            return None

        contents = self._build_contents(history=history, user_text=user_text, via_voice=via_voice)
        models_to_try: list[str] = []
        for m in (self.model, "gemini-2.5-flash", "gemini-2.0-flash"):
            if m and m not in models_to_try:
                models_to_try.append(m)

        for model_name in models_to_try:
            config_kwargs: dict[str, Any] = {
                "system_instruction": system_prompt,
                "temperature": 0.75,
                "max_output_tokens": 350,
                "response_mime_type": "application/json",
                "response_schema": KlausTurnSchema,
            }
            if hasattr(types, "ThinkingConfig") and "2.5" in model_name:
                config_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)

            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(**config_kwargs),
                )
            except Exception as exc:
                err_str = str(exc)
                if "thinking_config" in config_kwargs and "400" in err_str:
                    config_kwargs.pop("thinking_config", None)
                    try:
                        response = client.models.generate_content(
                            model=model_name,
                            contents=contents,
                            config=types.GenerateContentConfig(**config_kwargs),
                        )
                    except Exception as retry_exc:
                        self.last_error = str(retry_exc)
                        print(f"[GeminiKlausClient:{model_name}] error: {retry_exc}", file=sys.stderr)
                        continue
                else:
                    self.last_error = err_str
                    print(f"[GeminiKlausClient:{model_name}] error: {exc}", file=sys.stderr)
                    continue

            raw = (response.text or "").strip()
            if not raw:
                self.last_error = f"{model_name} bo'sh javob qaytardi"
                continue
            try:
                data = self._parse_json_payload(raw)
            except Exception as parse_exc:
                self.last_error = f"JSON parse xatosi: {parse_exc}"
                print(f"[GeminiKlausClient:{model_name}] JSON error: {parse_exc} | raw={raw[:200]}", file=sys.stderr)
                continue

            de = str(data.get("de") or data.get("reply") or "").strip()
            uz = str(data.get("uz") or "").strip()
            if not de:
                self.last_error = "Javobda 'de' maydoni bo'sh"
                continue

            return {
                "de": de,
                "uz": uz,
                "reply": de,
                "has_german_mistake": bool(data.get("has_german_mistake", False)),
                "is_repeated_mistake": bool(data.get("is_repeated_mistake", False)),
                "mistake_note": str(data.get("mistake_note", "")).strip(),
                "model": model_name,
            }

        return None

    @staticmethod
    def _pcm_to_wav(pcm_bytes: bytes, sample_rate: int = 24000) -> bytes:
        header = struct.pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF",
            36 + len(pcm_bytes),
            b"WAVE",
            b"fmt ",
            16,
            1,
            1,
            sample_rate,
            sample_rate * 2,
            2,
            16,
            b"data",
            len(pcm_bytes),
        )
        return header + pcm_bytes

    def synthesize_bilingual_tts(
        self,
        text: str,
        mood: str = "odatiy",
        api_key_override: str | None = None,
    ) -> tuple[bytes, str] | None:
        """Bitta chuqur erkak ovozda ham o'zbekcha (toza o'zbek aksentida), ham nemischa tabiiy tezlikda gapiradi."""
        client = self._get_client(api_key_override)
        if client is None or types is None:
            return None

        voice_map = {
            "jahldor": "Fenrir",
            "odatiy": "Charon",
            "mehribon": "Orus",
        }
        voice_name = voice_map.get(mood, "Charon")

        if mood == "jahldor":
            tone_hint = (
                "Speak aloud in a deep, gravelly, authoritative adult male baritone voice (angry, strict male teacher Herr Klaus). "
                "SPEAKING PACE: Speak at a brisk, natural, energetic everyday conversational speed — NEVER slow, NEVER dragged out. "
                "PRONUNCIATION: Speak all Uzbek sentences with a 100% natural, native Uzbek accent "
                "(pronounce o', g', sh, ch, q, x naturally in Uzbek). "
                "Speak only the German words and phrases with crisp, natural native German pronunciation:"
            )
        elif mood == "mehribon":
            tone_hint = (
                "Speak aloud in a deep, warm, steady adult male baritone voice (patient, kind male teacher Herr Klaus). "
                "SPEAKING PACE: Speak at a natural, fluent, everyday conversational speed — NOT slow, NOT robotic. "
                "PRONUNCIATION: Speak all Uzbek sentences with a 100% natural, native Uzbek accent. "
                "Speak only the German words and phrases with crisp, natural native German pronunciation:"
            )
        else:
            tone_hint = (
                "Speak aloud in a deep, calm, clear adult male baritone voice (male German teacher Herr Klaus). "
                "SPEAKING PACE: Speak at a natural, fluent, everyday conversational speed — NOT slow, NOT robotic. "
                "PRONUNCIATION: Speak all Uzbek sentences with a 100% natural, native Uzbek accent. "
                "Speak only the German words and phrases with crisp, natural native German pronunciation:"
            )

        for candidate_voice in (voice_name, "Charon"):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash-preview-tts",
                    contents=f"{tone_hint}\n\n{text}",
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                    voice_name=candidate_voice
                                )
                            )
                        ),
                    ),
                )
                candidates = getattr(response, "candidates", None) or []
                for cand in candidates:
                    parts = getattr(getattr(cand, "content", None), "parts", None) or []
                    for part in parts:
                        inline = getattr(part, "inline_data", None)
                        if inline and getattr(inline, "data", None):
                            raw_data = inline.data
                            if isinstance(raw_data, str):
                                import base64
                                raw_data = base64.b64decode(raw_data)
                            mime = (getattr(inline, "mime_type", "") or "").lower()
                            if "wav" in mime:
                                return raw_data, "audio/wav"
                            rate_m = re.search(r"rate=(\d+)", mime)
                            sr = int(rate_m.group(1)) if rate_m else 24000
                            return self._pcm_to_wav(raw_data, sr), "audio/wav"
            except Exception as exc:
                print(f"[GeminiKlausClient:TTS:{candidate_voice}] error: {exc}", file=sys.stderr)
                if candidate_voice == "Charon":
                    break
        return None
