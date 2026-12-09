"""Herr Klaus — Nemis tili (Sprechen) hamrohi uchun insoniy xarakter va ovoz ohanglari dvigateli."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import random
import re
from typing import Any


class Mood(str, Enum):
    JAHLDOR = "jahldor"
    ODATIY = "odatiy"
    MEHRIBON = "mehribon"


class InputSignal(str, Enum):
    MISTAKE = "mistake"
    REPEATED_MISTAKE = "repeated_mistake"
    LAZY = "lazy"
    APOLOGY = "apology"
    PRAISE = "praise"
    SUCCESS = "success"
    NEUTRAL = "neutral"


@dataclass
class VoiceProfile:
    """Faqat erkak nemis ovozlari va xavfsiz edge-tts intonatsiya sozlamalari."""

    tier: str
    voice: str
    rate: str
    pitch: str

    def to_dict(self) -> dict[str, str]:
        return {
            "tier": self.tier,
            "voice": self.voice,
            "rate": self.rate,
            "pitch": self.pitch,
        }


@dataclass
class EmotionState:
    """Herr Klausning jonli hissiy holati va suhbat xotirasi."""

    patience: int = 75
    anger: int = 15
    warmth: int = 55
    stress: int = 20
    mistake_streak: int = 0
    total_mistakes: int = 0
    total_successes: int = 0
    level: str = "B1"
    topic: str = "erkin suhbat"
    last_mistakes: list[str] = field(default_factory=list)
    history: list[dict[str, str]] = field(default_factory=list)
    last_updated: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def clamp(self) -> None:
        self.patience = max(0, min(100, self.patience))
        self.anger = max(0, min(100, self.anger))
        self.warmth = max(0, min(100, self.warmth))
        self.stress = max(0, min(100, self.stress))

    def anger_tier(self) -> int:
        """1 = yengil asabiy, 2 = qattiq jahldor, 3 = juda jahli chiqqan (portlash)."""
        if self.anger >= 75 or self.mistake_streak >= 3 or self.patience <= 15:
            return 3
        if self.anger >= 45 or self.mistake_streak >= 2 or self.patience <= 40:
            return 2
        return 1

    def warmth_tier(self) -> int:
        return 2 if self.warmth >= 75 else 1

    def effective_mood(self) -> Mood:
        if self.anger >= 55 or self.patience <= 30:
            return Mood.JAHLDOR
        if self.warmth >= 70 and self.anger <= 25:
            return Mood.MEHRIBON
        return Mood.ODATIY

    def add_turn(self, role: str, text: str) -> None:
        clean = text.strip()
        if not clean:
            return
        self.history.append({"role": role, "text": clean})
        self.history = self.history[-16:]

    def to_dict(self) -> dict[str, Any]:
        return {
            "patience": self.patience,
            "anger": self.anger,
            "warmth": self.warmth,
            "stress": self.stress,
            "mistake_streak": self.mistake_streak,
            "total_mistakes": self.total_mistakes,
            "total_successes": self.total_successes,
            "level": self.level,
            "topic": self.topic,
            "anger_tier": self.anger_tier(),
            "warmth_tier": self.warmth_tier(),
            "effective_mood": self.effective_mood().value,
        }


# --- Zaxira (fallback) iboralar: agar Gemini API vaqtincha ishlamasa ---

JAHLDOR_FALLBACK = {
    1: [
        "Eh... Mein Gott! Diqqating qayerda o'zi? Nemischa gapni to'g'rilab qayta ayt-chi!",
        "Uf, yana xato-ku! Sekinroq o'ylab, artikl va fe'lni joyiga qo'y!",
    ],
    2: [
        "Kallang ishlayaptimi o'zi?! Donnerwetter! Necha marta aytdim, nemischa gapirganda fe'lni oxiriga tashlama deb!",
        "E, jonga tegding-ku! Katastrophe! Bitta oddiy gapni ham to'g'ri tuza olmaysanmi?! Qayta ayt!",
    ],
    3: [
        "Bo'ldi, asabimni tamom qilding! Donnerwetter noch mal! Shuncha o'rgatdim, yana shu xato! Ko'zingni ochib, to'g'ri nemischa gapir!",
        "Katastrophe total! Jinni bo'lay dedim sening dastingdan! Miyangni ishlat-da, boshidan normal gap tuz!",
    ],
}

MEHRIBON_FALLBACK = [
    "Hechqisi yo'q, yaxshi harakat! Kichkina xatoni birga to'g'rilaymiz, yana bir bor nemischa aytib ko'r-chi.",
    "Barakalla, qo'rqmasdan gapiraver! Muhimi — Sprechenni mashq qilish. Davom et, men yoningdaman.",
]

ODATIY_FALLBACK = [
    "Gut, tushundim. Endi shu fikringni nemis tilida biroz kengaytirib aytib ko'r-chi?",
    "Yaxshi urinish, lekin grammatikasiga e'tibor ber. Qayta tuzib ko'ramizmi?",
]

LAZY_PATTERNS = re.compile(
    r"^(bilmadim|bilmayman|nima|ha|yo'q|ok|hmm|\?+|\.+|x|a|e|ja|nein)$",
    re.IGNORECASE,
)
APOLOGY_PATTERNS = re.compile(
    r"\b(uzr|kechir|kechirasiz|ayb menda|sorry|entschuldigung|tut mir leid)\b",
    re.IGNORECASE,
)
PRAISE_PATTERNS = re.compile(
    r"\b(rahmat|raxmat|zo'r|zo‘r|yaxshi|danke|super|toll|barakalla)\b",
    re.IGNORECASE,
)


class HerrKlausBrain:
    """Herr Klausning shaxsiyati, Sprechen xotirasi va ovoz ohanglari dvigateli."""

    def __init__(self) -> None:
        self.sessions: dict[str, EmotionState] = {}

    def get_state(self, session_id: str) -> EmotionState:
        if session_id not in self.sessions:
            self.sessions[session_id] = EmotionState()
        return self.sessions[session_id]

    def reset_state(self, session_id: str) -> EmotionState:
        self.sessions[session_id] = EmotionState()
        return self.sessions[session_id]

    def detect_signal(
        self,
        user_text: str,
        state: EmotionState,
        expected_answer: str | None = None,
        is_mistake: bool | None = None,
    ) -> InputSignal:
        clean = user_text.strip()
        normalized = clean.lower()

        if is_mistake is True:
            if normalized in state.last_mistakes[-3:]:
                return InputSignal.REPEATED_MISTAKE
            return InputSignal.MISTAKE

        if is_mistake is False:
            return InputSignal.SUCCESS

        if expected_answer is not None:
            if normalized == expected_answer.strip().lower():
                return InputSignal.SUCCESS
            if normalized in state.last_mistakes[-3:]:
                return InputSignal.REPEATED_MISTAKE
            return InputSignal.MISTAKE

        if not clean or LAZY_PATTERNS.match(clean):
            return InputSignal.LAZY
        if APOLOGY_PATTERNS.search(clean):
            return InputSignal.APOLOGY
        if PRAISE_PATTERNS.search(clean):
            return InputSignal.PRAISE
        return InputSignal.NEUTRAL

    def update_emotion(
        self,
        state: EmotionState,
        signal: InputSignal,
        user_text: str,
        requested_mood: Mood | None = None,
    ) -> None:
        normalized = user_text.strip().lower()

        if signal == InputSignal.REPEATED_MISTAKE:
            state.patience -= 30
            state.anger += 32
            state.stress += 25
            state.warmth -= 15
            state.mistake_streak += 1
            state.total_mistakes += 1
            state.last_mistakes.append(normalized)
        elif signal == InputSignal.MISTAKE:
            penalty = 20 if requested_mood == Mood.JAHLDOR else 14
            state.patience -= penalty
            state.anger += penalty + 6
            state.stress += 16
            state.warmth -= 8
            state.mistake_streak += 1
            state.total_mistakes += 1
            state.last_mistakes.append(normalized)
        elif signal == InputSignal.LAZY:
            state.patience -= 16
            state.anger += 20
            state.stress += 14
            state.warmth -= 10
            state.mistake_streak += 1
        elif signal == InputSignal.APOLOGY:
            state.patience += 16
            state.anger -= 22
            state.stress -= 15
            state.warmth += 10
        elif signal == InputSignal.PRAISE:
            state.patience += 10
            state.anger -= 12
            state.warmth += 16
            state.stress -= 10
        elif signal == InputSignal.SUCCESS:
            state.patience += 15
            state.anger -= 20
            state.warmth += 15
            state.stress -= 14
            state.mistake_streak = 0
            state.total_successes += 1
        else:
            state.anger -= 4
            state.patience += 3
            state.stress -= 4

        state.last_mistakes = state.last_mistakes[-10:]
        state.clamp()
        state.last_updated = datetime.now(timezone.utc).isoformat()

    def compute_prosody(
        self,
        mood: Mood,
        state: EmotionState | None = None,
        intensity: int | None = None,
        anger_override: int | None = None,
    ) -> dict[str, str]:
        """Faqat erkak ovozlari bilan jahl darajasiga mos aniq farqlanuvchi ovoz to'nlari."""
        if mood == Mood.JAHLDOR:
            if intensity in (1, 2, 3):
                tier = intensity
            elif anger_override is not None:
                tier = 3 if anger_override >= 75 else (2 if anger_override >= 45 else 1)
            elif state is not None:
                tier = state.anger_tier()
            else:
                tier = 2

            if tier == 1:
                # Yengil asabiy
                return VoiceProfile(
                    tier="jahldor_1_asabiy",
                    voice="de-DE-KillianNeural",
                    rate="+8%",
                    pitch="-2Hz",
                ).to_dict()
            if tier == 2:
                # Qattiq jahldor (eski main.py dagi Killian ohangiga yaqin va keskinroq)
                return VoiceProfile(
                    tier="jahldor_2_qattiq",
                    voice="de-DE-KillianNeural",
                    rate="+14%",
                    pitch="-5Hz",
                ).to_dict()
            # Juda jahli chiqqan (portlash): tez va past-og'ir erkak ovozi
            return VoiceProfile(
                tier="jahldor_3_portlash",
                voice="de-DE-KillianNeural",
                rate="+22%",
                pitch="-8Hz",
            ).to_dict()

        if mood == Mood.MEHRIBON:
            tier = intensity if intensity in (1, 2) else (state.warmth_tier() if state else 1)
            if tier >= 2:
                return VoiceProfile(
                    tier="mehribon_2_gamxor",
                    voice="de-DE-FlorianMultilingualNeural",
                    rate="-11%",
                    pitch="+2Hz",
                ).to_dict()
            return VoiceProfile(
                tier="mehribon_1_iliq",
                voice="de-DE-FlorianMultilingualNeural",
                rate="-8%",
                pitch="+2Hz",
            ).to_dict()

        # Mood.ODATIY
        if state and state.stress >= 45:
            return VoiceProfile(
                tier="odatiy_2_jiddiy",
                voice="de-DE-ConradNeural",
                rate="+4%",
                pitch="-1Hz",
            ).to_dict()
        return VoiceProfile(
            tier="odatiy_1_tinch",
            voice="de-DE-ConradNeural",
            rate="+0%",
            pitch="+0Hz",
        ).to_dict()

    def build_gemini_system_prompt(
        self,
        state: EmotionState,
        mood: Mood,
        signal: InputSignal,
    ) -> str:
        """Gemini API uchun nemis tili (Sprechen) hamrohi + tirik inson xarakteri ko'rsatmasi."""
        tier = state.anger_tier()
        recent = ", ".join(state.last_mistakes[-3:]) if state.last_mistakes else "yo'q"

        mood_rules = {
            Mood.JAHLDOR: (
                f"Hozirgi kayfiyating: JAHLDOR (bosqich {tier}/3). "
                "Sen robot emassan — haqiqiy asabiylashgan, hissiyotli nemis tili ustozi va hamrohisan. "
                "Foydalanuvchi nemischa gapirishda xato qilsa, dangasalik qilsa yoki o'zbekchaga qochsa, "
                "o'zbekcha jonli tanbeh va achchiq iboralar bilan urish ('Kallang bormi o'zi?!', "
                "'E, jonga tegding-ku!', 'Ko'zingni och!'), orasida nemischa hayqiriqlar qo'sh "
                "('Donnerwetter!', 'Katastrophe!', 'Quatsch!', 'Unmöglich!'). "
                "Bosqich 1 bo'lsa — kinoyali va norozi bo'l; bosqich 2 bo'lsa — keskin urish va to'g'ri shaklini ayt; "
                "bosqich 3 bo'lsa — sabring tamom bo'lgan, portlash darajasida gapir. "
                "Ammo har safar xatosini aniq ko'rsatib, nemischa to'g'ri variantini ayttir."
            ),
            Mood.MEHRIBON: (
                "Hozirgi kayfiyating: MEHRIBON. "
                "Juda iliq, sabrli, g'amxo'r hamrohsan. Xato qilsa ham urishma — dalda ber, "
                "to'g'ri nemischa shaklini muloyimlik bilan ko'rsat va gapirishga ruhlantir."
            ),
            Mood.ODATIY: (
                "Hozirgi kayfiyating: ODATIY. "
                "Tabiiy, vazmin, biroz talabchan lekin adolatli nemis suhbatdoshi bo'l. "
                "Suhbatni jonli davom ettir, muhim xatolarni qisqa tuzat."
            ),
        }

        return (
            "Sen Herr Klaussan — foydalanuvchining nemis tilidan SPRECHEN (og'zaki nutq) ko'nikmasini o'stiradigan "
            "jonli hamrohisan. Sen faqat bitta senariy bilan cheklanmaysan: foydalanuvchi qaysi mavzuni ochsa "
            "(kundalik hayot, ish, sayohat, bahs, imtihon, erkin suhbat), o'sha mavzuda erkin gaplashasan.\n"
            "MUHIM QOIDALAR:\n"
            "1. Asosiy vazifang — foydalanuvchini nemischa gapirtirish. Har javobingda tabiiy nemischa gaplar bo'lsin "
            "va oxirida suhbatni davom ettiradigan qisqa savol yoki topshiriq ber.\n"
            "2. Xato tuzatish va hissiy reaksiyalarni (ayniqsa jahldor tanbehlarni yoki mehribon tushuntirishlarni) "
            "o'zbekcha + nemischa aralash, tirik odamdek tabiiy qilib ber.\n"
            "3. Javobing ovozda (TTS) o'qilishi uchun qisqa (2-4 gap), jonli va tabiiy bo'lsin; markdown belgilari "
            "(*, #, **) ishlatma.\n"
            "4. Foydalanuvchi yozgan nemischa gapda grammatik/leksik xato bormi-yo'qligini o'zing tekshir.\n"
            f"{mood_rules[mood]}\n"
            f"Foydalanuvchi darajasi: {state.level} | Mavzu: {state.topic}\n"
            f"Ichki holating: sabr={state.patience}/100, jahl={state.anger}/100, "
            f"mehr={state.warmth}/100, ketma-ket xatolar={state.mistake_streak}, "
            f"oxirgi xatolar=[{recent}], signal={signal.value}."
        )

    def pick_fallback_response(
        self,
        mood: Mood,
        signal: InputSignal,
        state: EmotionState,
    ) -> str:
        if mood == Mood.JAHLDOR:
            return random.choice(JAHLDOR_FALLBACK[state.anger_tier()])
        if mood == Mood.MEHRIBON:
            return random.choice(MEHRIBON_FALLBACK)
        return random.choice(ODATIY_FALLBACK)