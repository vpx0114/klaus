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
    topic: str = "O'zi haqida gapirish (Sich vorstellen)"
    last_mistakes: list[str] = field(default_factory=list)
    mistake_notes: list[str] = field(default_factory=list)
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
        """1 = keskin asabiy, 2 = qattiq jahldor, 3 = portlash (juda jahli chiqqan)."""
        if self.anger >= 75 or self.mistake_streak >= 2 or self.patience <= 20:
            return 3
        if self.anger >= 45 or self.mistake_streak >= 1 or self.patience <= 45:
            return 2
        return 1

    def warmth_tier(self) -> int:
        return 2 if self.warmth >= 70 else 1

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
        {
            "de": "Was soll das denn?! Sag den Satz noch einmal auf Deutsch, aber diesmal richtig!",
            "uz": "Bu nima qilganing?! Diqqating qayerda o'zi? Gapni boshidan to'g'rilab ayt-chi!",
        },
        {
            "de": "Also bitte! Denk kurz nach und stell das Verb an die richtige Stelle!",
            "uz": "Uf, yana shunaqami! Sekinroq o'ylab, fe'lni joyiga qo'yib gapir!",
        },
    ],
    2: [
        {
            "de": "Donnerwetter! Wie oft soll ich das noch erklären?! Sag es sofort richtig!",
            "uz": "Kallang ishlayaptimi o'zi?! Necha marta tushuntirishim kerak?! Hozirning o'zida to'g'ri ayt!",
        },
        {
            "de": "Katastrophe! Du machst schon wieder denselben Fehler! Konzentrier dich!",
            "uz": "Ey, jonga tegding-ku! Bitta oddiy gapni ham eplay olmaysanmi?! Miya bormi o'zi?!",
        },
    ],
    3: [
        {
            "de": "Es reicht mir jetzt! Machst du dich über mich lustig?! Sprich endlich vernünftig Deutsch!",
            "uz": "Ey, sen o'zi meni kamsityapsanmi?! Shuncha aytdim, yana shu ahmoqona xato! Sabrim tugadi, ko'zingni ochib normal gapir!",
        },
        {
            "de": "Unmöglich! Katastrophe total! Willst du mich veräppeln?! Noch einmal von vorn, und zwar ohne Fehler!",
            "uz": "Bo'ldi, asabimni tamom qilding! Ataylab ustimdan kulyapsanmi?! Boshidan ayt, xatosiz!",
        },
    ],
}

MEHRIBON_FALLBACK = [
    {
        "de": "Kein Problem, mein Freund! Jeder macht am Anfang Fehler. Versuch es noch einmal ganz ruhig!",
        "uz": "Hechqisi yo'q, barakalla! Boshida hamma xato qiladi, aslo xijolat bo'lma. Yana bir bor xotirjam urinib ko'r-chi, men yoningdaman!",
    },
    {
        "de": "Super, dass du weiter sprichst! Wir verbessern das zusammen, Schritt für Schritt.",
        "uz": "Juda zo'r harakat qilyapsan! Muhimi qo'rqmasdan gapirish. Kichkina xatoni birga muloyimlik bilan to'g'rilaymiz!",
    },
]

ODATIY_FALLBACK = [
    {
        "de": "Gut, ich habe verstanden. Kannst du das jetzt auf Deutsch etwas genauer sagen?",
        "uz": "Tushundim. Endi shu fikringni nemis tilida aniqroq va grammatikasiga e'tibor berib aytib ko'r-chi.",
    },
    {
        "de": "Ein guter Versuch, aber achte auf die Grammatik. Probier es noch einmal.",
        "uz": "Yaxshi urinish, lekin grammatikasida biroz xato bor. Qayta tuzib ko'ramiz.",
    },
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

    def reset_state(self, session_id: str, mood: Mood | None = None) -> EmotionState:
        state = EmotionState()
        if mood == Mood.JAHLDOR:
            state.patience = 45
            state.anger = 45
            state.warmth = 15
            state.stress = 45
        elif mood == Mood.MEHRIBON:
            state.patience = 95
            state.anger = 0
            state.warmth = 90
            state.stress = 5
        self.sessions[session_id] = state
        return state

    def sync_mood_baseline(self, state: EmotionState, requested_mood: Mood | None) -> None:
        """Tanlangan xarakterga mos boshlang'ich hissiy chegaralarni ushlab turadi."""
        if requested_mood == Mood.JAHLDOR:
            state.anger = max(state.anger, 42)
            state.patience = min(state.patience, 50)
            state.warmth = min(state.warmth, 20)
        elif requested_mood == Mood.MEHRIBON:
            state.anger = min(state.anger, 10)
            state.patience = max(state.patience, 85)
            state.warmth = max(state.warmth, 80)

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
            if normalized in state.last_mistakes[-3:] or state.mistake_streak >= 1:
                return InputSignal.REPEATED_MISTAKE
            return InputSignal.MISTAKE

        if is_mistake is False:
            return InputSignal.SUCCESS

        if expected_answer is not None:
            if normalized == expected_answer.strip().lower():
                return InputSignal.SUCCESS
            if normalized in state.last_mistakes[-3:] or state.mistake_streak >= 1:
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
        spicy: bool = False,
        mistake_note: str = "",
    ) -> None:
        normalized = user_text.strip().lower()

        if requested_mood == Mood.MEHRIBON:
            # Mehribon rejimda Herr Klaus hech qachon jahldor bo'lmaydi
            if signal in (InputSignal.MISTAKE, InputSignal.REPEATED_MISTAKE, InputSignal.LAZY):
                state.mistake_streak += 1
                state.total_mistakes += 1
                state.last_mistakes.append(normalized)
                state.warmth = min(100, state.warmth + 4)
                state.patience = max(80, state.patience)
                state.anger = 0
            elif signal == InputSignal.SUCCESS:
                state.mistake_streak = 0
                state.total_successes += 1
                state.warmth = min(100, state.warmth + 10)
                state.patience = 100
                state.anger = 0
            else:
                state.warmth = min(100, state.warmth + 5)
                state.anger = 0
        elif signal == InputSignal.REPEATED_MISTAKE:
            boost = 15 if (requested_mood == Mood.JAHLDOR or spicy) else 0
            state.patience -= 35 + boost
            state.anger += 38 + boost
            state.stress += 28
            state.warmth -= 20
            state.mistake_streak += 1
            state.total_mistakes += 1
            state.last_mistakes.append(normalized)
        elif signal == InputSignal.MISTAKE:
            if requested_mood == Mood.JAHLDOR:
                # 1-xatodayoq darhol qattiq jahli chiqadi (Tier 2+)
                state.patience -= 28 if spicy else 22
                state.anger += 32 if spicy else 24
                state.stress += 22
                state.warmth -= 15
            else:
                state.patience -= 14
                state.anger += 16
                state.stress += 14
                state.warmth -= 8
            state.mistake_streak += 1
            state.total_mistakes += 1
            state.last_mistakes.append(normalized)
        elif signal == InputSignal.LAZY:
            if requested_mood == Mood.JAHLDOR:
                state.patience -= 25
                state.anger += 28
            else:
                state.patience -= 14
                state.anger += 16
            state.stress += 16
            state.warmth -= 10
            state.mistake_streak += 1
        elif signal == InputSignal.APOLOGY:
            if requested_mood == Mood.JAHLDOR:
                # Jahldor ustoz uzrdan darhol yumshamaydi
                state.patience += 6
                state.anger -= 6
            else:
                state.patience += 16
                state.anger -= 20
                state.warmth += 10
            state.stress -= 10
        elif signal == InputSignal.PRAISE:
            state.patience += 10
            state.anger -= 10
            state.warmth += 16
            state.stress -= 10
        elif signal == InputSignal.SUCCESS:
            if requested_mood == Mood.JAHLDOR:
                state.patience += 8
                state.anger -= 10
            else:
                state.patience += 15
                state.anger -= 20
                state.warmth += 15
            state.stress -= 12
            state.mistake_streak = 0
            state.total_successes += 1
        else:
            if requested_mood != Mood.JAHLDOR:
                state.anger -= 4
                state.patience += 3
                state.stress -= 4

        if mistake_note:
            state.mistake_notes.append(mistake_note)
            state.mistake_notes = state.mistake_notes[-6:]

        state.last_mistakes = state.last_mistakes[-10:]
        state.clamp()
        self.sync_mood_baseline(state, requested_mood)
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
                return VoiceProfile(
                    tier="jahldor_1_asabiy",
                    voice="de-DE-KillianNeural",
                    rate="+10%",
                    pitch="-3Hz",
                ).to_dict()
            if tier == 2:
                return VoiceProfile(
                    tier="jahldor_2_qattiq",
                    voice="de-DE-KillianNeural",
                    rate="+17%",
                    pitch="-6Hz",
                ).to_dict()
            return VoiceProfile(
                tier="jahldor_3_portlash",
                voice="de-DE-KillianNeural",
                rate="+24%",
                pitch="-10Hz",
            ).to_dict()

        if mood == Mood.MEHRIBON:
            tier = intensity if intensity in (1, 2) else (state.warmth_tier() if state else 2)
            if tier >= 2:
                return VoiceProfile(
                    tier="mehribon_2_gamxor",
                    voice="de-DE-FlorianMultilingualNeural",
                    rate="-11%",
                    pitch="+3Hz",
                ).to_dict()
            return VoiceProfile(
                tier="mehribon_1_iliq",
                voice="de-DE-FlorianMultilingualNeural",
                rate="-7%",
                pitch="+2Hz",
            ).to_dict()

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
        spicy: bool = False,
        via_voice: bool = False,
        phrases: list[str] | None = None,
    ) -> str:
        """Gemini API uchun nemis tili (Sprechen) hamrohi + tirik inson xarakteri ko'rsatmasi."""
        tier = state.anger_tier()
        recent = ", ".join(state.last_mistakes[-3:]) if state.last_mistakes else "yo'q"
        recent_notes = "; ".join(state.mistake_notes[-3:]) if state.mistake_notes else "yo'q"

        if mood == Mood.JAHLDOR:
            spicy_note = (
                " QO'SHIMCHA REJIM (18+ OCHIQ): O'ta keskin, achchiq, zaharxanda va murosasiz bo'l; "
                "talabani qattiq siqib gapirtir (lekin haqoratli so'kish/fahsh so'zlarsiz, odamdek achchiq tanbeh bilan)."
                if spicy
                else ""
            )
            mood_rule = (
                f"Hozirgi xaraktering: JAHLDOR (g'azab bosqichi {tier}/3, ketma-ket xatolar={state.mistake_streak}).\n"
                "Sen robot emassan — sabri tez tugaydigan, hissiyotli, qattiqqo'l tirik nemis professorisan.\n"
                "- BOSQICH 1 (birinchi murojaat/yengil asabiy): Norozi, keskin va talabchan bo'l ('Also bitte!', 'Was ist das denn?!').\n"
                "- BOSQICH 2 (xato qilganda): Rostdan jahling chiqsin! Keskin urish, o'zbekcha jonli tanbeh ber "
                "('Kallang ishlayaptimi o'zi?!', 'Diqqating qayerda?!', 'Oddiy gapni ham to'g'ri tuza olmaysanmi?!'), "
                "nemischa hayqiriq qo'sh ('Donnerwetter!', 'Katastrophe!', 'Quatsch!') va to'g'ri nemischa shaklini talab qil.\n"
                "- BOSQICH 3 (yana xato qilsa yoki xatoni takrorlasa): SABRING TAMOM! Xuddi haqiqiy odam jahli chiqib portlagandek gapir: "
                "'Ey, sen o'zi meni kamsityapsanmi?!', 'Ataylab asabimga o'ynayapsanmi?!', 'Necha marta aytish kerak axir?!', "
                "'Unmöglich! Machst du dich über mich lustig?!' kabi tabiiy insoniy g'azab bilan urish va to'g'ri gapni qayta ayttir.\n"
                "Agar talaba to'g'ri javob bersa ham birdaniga yumshab ketma: 'Na endlich! Buni oldinroq aytsang bo'lardi-ku!' deb davom et."
                f"{spicy_note}"
            )
        elif mood == Mood.MEHRIBON:
            w_tier = state.warmth_tier()
            mood_rule = (
                f"Hozirgi xaraktering: MEHRIBON (iliqlik darajasi {w_tier}/2).\n"
                "Sen jahldor ustozning MUTLAQO TESKARISISAN: o'ta mehribon, g'amxo'r, sabrli va samimiy erkak ustozsan.\n"
                "- Talaba xato qilsa ham (hatto bir necha marta takrorlasa ham!) ASLO koyima, asabiylashma va bosim o'tkazma.\n"
                "- Aksincha, iliq mehr ko'rsat: 'Hechqisi yo'q, aziz do'stim/ukam!', 'Xato qilish — o'rganishning belgisi, qo'rqma!', "
                "'Barakalla, juda yaxshi urinyapsan, men sening yoningdaman!' deb dalda ber.\n"
                "- Nemischa qismida muloyim maqta ('Sehr gut!', 'Kein Problem!', 'Das schaffst du!'), to'g'ri variantini yumshoq ko'rsat va mehr bilan davom ettir."
            )
        else:
            mood_rule = (
                "Hozirgi xaraktering: ODATIY.\n"
                "Tabiiy, vazmin, aniq va chinakam qiziquvchan erkak nemis tili ustozisan. "
                "Na haddan tashqari jahldor, na haddan tashqari erkalovchi bo'l — xotirjam, adolatli va jonli suhbatdosh bo'l. "
                "Xato bo'lsa bosiq va aniq tuzat, to'g'ri bo'lsa qisqa tasdiqlab mavzuni davom ettir."
            )

        topic_rule = (
            f"MAVZU QOIDASI: Quyidagi dars iboralari doirasida speaking qil: {' | '.join(phrases)}"
            if phrases
            else f'MAVZU QOIDASI: Suhbat mavzusi — "{state.topic}". Talabani shu mavzuda nemischa gapirtir.'
        )

        voice_note = (
            "Talaba hozir MIKROFON orqali og'zaki gapirdi. "
            if via_voice
            else ""
        )

        return (
            "Sen Herr Klaussan — foydalanuvchining nemis tilidan SPRECHEN (og'zaki nutq) ko'nikmasini o'stiradigan tirik odamdek hamrohisan.\n"
            "JUDA MUHIM QOIDALAR:\n"
            "1. TIL QOIDASI: Faqat NEMIS tili (Deutsch) va O'ZBEK tili (lotin yozuvi)dan foydalan! Inglizcha yoki ruscha birorta ham so'z ishlatma.\n"
            "2. OG'ZAKI NUTQ (SPEAKING) QOIDASI: Tinish belgilari (nuqta, vergul, so'roq/undov belgisi), bosh/kichik harflar yoki yozuv imlosi haqida ASLO gapirma va xato deb hisoblama! Faqat gapning ma'nosi, grammatikasi (artikl, fe'l tuslanishi, so'z tartibi) va so'z tanlashini tekshir.\n"
            "3. AJRATILGAN FORMAT: 'de' maydonida FAQAT sof nemischa gap bo'lsin (ovozda nemischa o'qiladi, ichida o'zbekcha so'z bo'lmasin, 1-3 qisqa jonli gap). "
            "'uz' maydonida esa xarakteringga mos o'zbekcha hissiy reaksiya, xato izohi yoki tarjima bo'lsin (1-3 qisqa gap, markdownsiz: *, #, ** ishlatma).\n"
            f"4. {voice_note}Foydalanuvchi nemischa gapida grammatik/leksik xato qilganini o'zing aniq bahola.\n"
            f"{mood_rule}\n"
            f"{topic_rule}\n"
            f"Foydalanuvchi darajasi: {state.level} | Holat: sabr={state.patience}/100, jahl={state.anger}/100, "
            f"mehr={state.warmth}/100, ketma-ket xatolar={state.mistake_streak}, oxirgi xatolar=[{recent}], "
            f"oldingi xato izohlari=[{recent_notes}], signal={signal.value}."
        )

    def pick_fallback_response(
        self,
        mood: Mood,
        signal: InputSignal,
        state: EmotionState,
    ) -> dict[str, str]:
        if mood == Mood.JAHLDOR:
            return random.choice(JAHLDOR_FALLBACK[state.anger_tier()])
        if mood == Mood.MEHRIBON:
            return random.choice(MEHRIBON_FALLBACK)
        return random.choice(ODATIY_FALLBACK)