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


MOOD_GREETINGS: dict[Mood, dict[str, str]] = {
    Mood.MEHRIBON: {
        "de": "Hallo! Schön, dass du da bist! Ich bin Herr Klaus. Wie heißt du?",
        "uz": "Salom! Men Herr Klausman. Ismingiz nima? Nemischa 'Wie heißt du?' deb javob bering.",
    },
    Mood.ODATIY: {
        "de": "Guten Tag! Ich bin Herr Klaus. Wie heißen Sie und was machen Sie?",
        "uz": "Assalomu alaykum! Men Herr Klausman. 'Wie heißen Sie?' — ismingiz nima?",
    },
    Mood.JAHLDOR: {
        "de": "Na endlich! Ich bin Herr Klaus. Sag mir sofort: Wie heißt du?!",
        "uz": "Xayriyat-e! Men Herr Klausman. 'Wie heißt du?!' — tezroq ayt!",
    },
}


@dataclass
class VoiceProfile:
    """Faqat erkak nemis va o'zbek ovozlari hamda tabiiy tezlikdagi edge-tts sozlamalari."""

    tier: str
    voice: str
    rate: str
    pitch: str
    uz_voice: str = "uz-UZ-SardorNeural"
    uz_rate: str = "+10%"
    uz_pitch: str = "-3Hz"

    def to_dict(self) -> dict[str, str]:
        return {
            "tier": self.tier,
            "voice": self.voice,
            "rate": self.rate,
            "pitch": self.pitch,
            "uz_voice": self.uz_voice,
            "uz_rate": self.uz_rate,
            "uz_pitch": self.uz_pitch,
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


# --- Zaxira (fallback) iboralar: faqat Gemini API umuman ishlamaganda ---

JAHLDOR_FALLBACK = {
    1: [
        {
            "de": "Sag den Satz noch einmal auf Deutsch, aber diesmal richtig!",
            "uz": "Bu nima qilganing?! Diqqating qayerda o'zi? Gapni boshidan to'g'rilab nemischa ayt-chi!",
        },
        {
            "de": "Stell das Verb an die richtige Stelle!",
            "uz": "Uf, yana shunaqami! O'ylab, fe'lni joyiga qo'yib nemischa gapir!",
        },
    ],
    2: [
        {
            "de": "Sag es sofort richtig!",
            "uz": "Ahmoq! Kallang ishlayaptimi o'zi?! Necha marta tushuntirishim kerak?! Hozirning o'zida to'g'ri ayt!",
        },
        {
            "de": "Konzentrier dich und sag es noch einmal!",
            "uz": "Laqma, jonga tegding-ku! Bitta oddiy gapni ham eplay olmaysanmi?! Miya bormi o'zi senda?!",
        },
    ],
    3: [
        {
            "de": "Sprich endlich vernünftig Deutsch!",
            "uz": "Eshak miya, sen o'zi meni kamsityapsanmi?! Shuncha aytdim, yana shu ahmoqona xato! Sabrim tugadi, ko'zingni ochib normal gapir!",
        },
        {
            "de": "Noch einmal von vorn, und zwar ohne Fehler!",
            "uz": "Tupoymisan nima balo?! Asabimni tamom qilding-ku! Ataylab ustimdan kulyapsanmi?! Boshidan ayt, xatosiz!",
        },
    ],
}

MEHRIBON_FALLBACK = [
    {
        "de": "Versuch es noch einmal ganz ruhig!",
        "uz": "Hechqisi yo'q, barakalla! Boshida hamma xato qiladi, aslo xijolat bo'lma. Yana bir bor urinib ko'r-chi, men yoningdaman!",
    },
    {
        "de": "Wir verbessern das zusammen, Schritt für Schritt.",
        "uz": "Juda zo'r harakat qilyapsan! Muhimi qo'rqmasdan gapirish. Kichkina xatoni birga to'g'rilaymiz!",
    },
]

ODATIY_FALLBACK = [
    {
        "de": "Kannst du das jetzt auf Deutsch etwas genauer sagen?",
        "uz": "Tushundim. Endi shu fikringni nemis tilida aniqroq va grammatikasiga e'tibor berib aytib ko'r-chi.",
    },
    {
        "de": "Probier es noch einmal.",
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

    def sync_mood_baseline(
        self,
        state: EmotionState,
        requested_mood: Mood | None,
    ) -> None:
        if requested_mood == Mood.JAHLDOR:
            state.anger = max(state.anger, 65)
            state.patience = min(state.patience, 30)
            state.warmth = min(state.warmth, 30)
        elif requested_mood == Mood.MEHRIBON:
            state.warmth = max(state.warmth, 80)
            state.anger = min(state.anger, 15)
            state.patience = max(state.patience, 80)
        elif requested_mood == Mood.ODATIY:
            state.anger = min(state.anger, 40)
            state.patience = max(state.patience, 50)
        state.clamp()

    def seed_greeting(self, state: EmotionState, mood: Mood) -> None:
        """Agar suhbat yangi bo'lsa, Klausning birinchi salomlashishini tarixga qo'shadi."""
        if state.history:
            return
        greet = MOOD_GREETINGS.get(mood, MOOD_GREETINGS[Mood.ODATIY])
        state.add_turn("assistant", greet["uz"])

    def reset_state(self, session_id: str, mood: Mood | None = None) -> EmotionState:
        state = EmotionState()
        self.sync_mood_baseline(state, mood)
        self.sessions[session_id] = state
        return state

    def detect_signal(
        self,
        user_text: str,
        state: EmotionState,
        expected_answer: str | None = None,
        is_mistake: bool | None = None,
    ) -> InputSignal:
        clean = user_text.strip()
        if is_mistake is True:
            return (
                InputSignal.REPEATED_MISTAKE
                if state.mistake_streak >= 1
                else InputSignal.MISTAKE
            )
        if is_mistake is False:
            return InputSignal.SUCCESS

        if expected_answer:
            norm_u = re.sub(r"[.!?,;:«»\"']", "", clean.lower()).strip()
            norm_e = re.sub(r"[.!?,;:«»\"']", "", expected_answer.lower()).strip()
            if norm_u == norm_e:
                return InputSignal.SUCCESS
            return (
                InputSignal.REPEATED_MISTAKE
                if state.mistake_streak >= 1
                else InputSignal.MISTAKE
            )

        if LAZY_PATTERNS.match(clean):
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
        user_text: str = "",
        requested_mood: Mood | None = None,
        spicy: bool = False,
        mistake_note: str = "",
    ) -> None:
        delta = 14 if spicy else 10
        if signal == InputSignal.REPEATED_MISTAKE:
            state.mistake_streak += 1
            state.total_mistakes += 1
            state.anger += delta + 8
            state.patience -= delta + 8
            state.stress += 12
            state.warmth -= 8
        elif signal in (InputSignal.MISTAKE, InputSignal.LAZY):
            state.mistake_streak += 1
            state.total_mistakes += 1
            state.anger += delta
            state.patience -= delta
            state.stress += 8
            state.warmth -= 4
        elif signal == InputSignal.SUCCESS:
            state.mistake_streak = 0
            state.total_successes += 1
            state.anger -= 10
            state.patience += 8
            state.warmth += 8
            state.stress -= 8
        elif signal == InputSignal.APOLOGY:
            state.anger -= 6
            state.patience += 5
            state.warmth += 4
        elif signal == InputSignal.PRAISE:
            state.warmth += 6
            state.anger -= 4

        if signal in (InputSignal.MISTAKE, InputSignal.REPEATED_MISTAKE):
            norm = user_text.strip().lower()
            if norm:
                state.last_mistakes.append(norm)
                state.last_mistakes = state.last_mistakes[-10:]
            if mistake_note:
                state.mistake_notes.append(mistake_note)
                state.mistake_notes = state.mistake_notes[-10:]

        state.last_updated = datetime.now(timezone.utc).isoformat()
        state.clamp()
        if requested_mood is not None:
            self.sync_mood_baseline(state, requested_mood)

    def compute_prosody(
        self,
        mood: Mood,
        state: EmotionState | None = None,
        intensity: int | None = None,
        anger_override: int | None = None,
    ) -> dict[str, str]:
        if mood == Mood.JAHLDOR:
            tier_num = intensity or (
                3
                if (anger_override is not None and anger_override >= 75)
                else (state.anger_tier() if state else 2)
            )
            rates = {1: "+14%", 2: "+18%", 3: "+22%"}
            pitches = {1: "-4Hz", 2: "-6Hz", 3: "-8Hz"}
            uz_rates = {1: "+12%", 2: "+16%", 3: "+20%"}
            uz_pitches = {1: "-3Hz", 2: "-5Hz", 3: "-7Hz"}
            return VoiceProfile(
                tier=f"jahldor_{tier_num}",
                voice="de-DE-KillianNeural",
                rate=rates.get(tier_num, "+18%"),
                pitch=pitches.get(tier_num, "-6Hz"),
                uz_voice="uz-UZ-SardorNeural",
                uz_rate=uz_rates.get(tier_num, "+16%"),
                uz_pitch=uz_pitches.get(tier_num, "-5Hz"),
            ).to_dict()
        if mood == Mood.MEHRIBON:
            return VoiceProfile(
                tier="mehribon",
                voice="de-DE-ConradNeural",
                rate="+6%",
                pitch="-2Hz",
                uz_voice="uz-UZ-SardorNeural",
                uz_rate="+8%",
                uz_pitch="-2Hz",
            ).to_dict()
        return VoiceProfile(
            tier="odatiy",
            voice="de-DE-ConradNeural",
            rate="+8%",
            pitch="-3Hz",
            uz_voice="uz-UZ-SardorNeural",
            uz_rate="+10%",
            uz_pitch="-3Hz",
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
        tier = state.anger_tier()
        recent = "; ".join(state.last_mistakes[-3:]) or "yo'q"
        recent_notes = "; ".join(state.mistake_notes[-3:]) or "yo'q"

        if mood == Mood.JAHLDOR:
            spicy_note = (
                "\n- 18+ OCHIQ REJIM YOQILGAN: O'ta keskin, zaharxanda, achchiq va murosasiz bo'l; "
                "o'zbekcha qismida talabani yanada qattiqroq so'kib, siqib gapirtir "
                "('Eshak!', 'Tupoymisan?!', 'Laqma!', 'Kallang ishlaydimi o'zi?!' — faqat fahsh so'zlarsiz)."
                if spicy
                else ""
            )
            mood_rule = (
                f"HOZIRGI XARAKTERING: JAHLDOR (g'azab bosqichi {tier}/3, ketma-ket xatolar={state.mistake_streak}).\n"
                "Sen sun'iy intellekt yoki xushmuomala yordamchi EMASSAN! Sen o'zbek tilida gapirib nemis tilini o'rgatadigan, "
                "sabri tez tugaydigan, qattiqqo'l va asabiy erkak ustozsan.\n"
                "ASOSIY O'QITISH TUZILISHI:\n"
                "1) 'uz' maydoni — OVOZDA O'QILADIGAN ASOSIY NUTQ! Hamma gap O'ZBEKCHA bo'lsin, faqat kerakli nemischa ibora, to'g'ri shakl yoki savolni o'zbekcha gap ichida qo'shtirnoq ('...') bilan keltir! "
                "Agar talaba xato qilsa, HAR DOIM o'zbekchada so'kib boshla ('Eshak, tupoymisan?!', 'Ahmoq!', 'Kallang bormi o'zi?!', 'Laqma!'), keyin nimani so'raganingni va to'g'ri nemischa javobni o'zbekcha tushuntirish ichida aniq ko'rsat.\n"
                "2) 'de' maydoni — faqat ekranda ko'rsatiladigan qisqa kerakli nemischa kalit ibora yoki keyingi savol (ovozda alohida o'qilmaydi!).\n"
                "- Talaba TO'G'RI gapirsa ham birdaniga yumshab ketma: 'Xayriyat-e, shuni oldinroq aytsang bo'lardi-ku! Endi keyingi savolga javob ber:' deb davom et.\n"
                "NAMUNA DIALOG (JAHLDOR):\n"
                "  Talaba: 'Ich komme Usbekistan'\n"
                "  Javob: {\"de\": \"Ich komme aus Usbekistan.\", "
                "\"uz\": \"Eshak, tupoymisan?! Men senga qayerdansiz deb 'Woher kommen Sie?' dedim-ku! Bunga 'Ich komme aus Usbekistan' deb 'aus' bilan javob berasan! Qani, to'g'rilab ayt!\", "
                "\"has_german_mistake\": true, \"is_repeated_mistake\": false, \"mistake_note\": \"aus predlogi tushib qoldi\"}\n"
                "  Talaba: 'Ich heiße Ali.'\n"
                "  Javob: {\"de\": \"Woher kommen Sie?\", "
                "\"uz\": \"Xayriyat-e, Ali! Buni eplading. Endi ayt-chi: 'Woher kommen Sie?' — qayerdansan? Lanjlik qilma!\", "
                "\"has_german_mistake\": false, \"is_repeated_mistake\": false, \"mistake_note\": \"\"}"
                f"{spicy_note}"
            )
        elif mood == Mood.MEHRIBON:
            w_tier = state.warmth_tier()
            mood_rule = (
                f"HOZIRGI XARAKTERING: MEHRIBON (iliqlik darajasi {w_tier}/2).\n"
                "Sen o'zbek tilida mehr bilan tushuntirib nemis tilini o'rgatadigan sabrli va g'amxo'r erkak ustozsan.\n"
                "- 'uz' maydoni — OVOZDA O'QILADIGAN ASOSIY NUTQ: hamma gap o'zbekchada bo'lsin, faqat kerakli nemischa savol yoki to'g'ri iborani o'zbekcha gap ichida qo'shtirnoq ('...') bilan keltir.\n"
                "- 'de' maydoni — ekranda ko'rsatiladigan qisqa kerakli nemischa ibora yoki keyingi savol (ovozda alohida o'qilmaydi).\n"
                "NAMUNA DIALOG (MEHRIBON):\n"
                "  Talaba: 'Ich komme Usbekistan'\n"
                "  Javob: {\"de\": \"Ich komme aus Usbekistan.\", "
                "\"uz\": \"Hechqisi yo'q, barakalla! Men sizdan 'Woher kommen Sie?' deb so'ragan edim. Bunga 'Ich komme aus Usbekistan' deb 'aus' qo'shib javob beriladi. Qani, yana bir bor aytib ko'ring!\", "
                "\"has_german_mistake\": true, \"is_repeated_mistake\": false, \"mistake_note\": \"aus predlogi kerak\"}"
            )
        else:
            spicy_note = (
                "\n- 18+ OCHIQ REJIM YOQILGAN: Odatdagidan biroz talabchanroq va keskinroq o'rgat."
                if spicy
                else ""
            )
            strict_note = (
                "\n- Talaba ketma-ket xato qilyapti, shuning uchun ohangni jiddiyroq va talabchanroq qil."
                if state.mistake_streak >= 2 or state.anger >= 50
                else ""
            )
            mood_rule = (
                "HOZIRGI XARAKTERING: ODATIY.\n"
                "Sen o'zbek tilida aniq, bosiq va tushunarli qilib nemis tilini o'rgatadigan erkak ustozsan.\n"
                "- 'uz' maydoni — OVOZDA O'QILADIGAN ASOSIY NUTQ: hamma gap o'zbekchada bo'lsin, faqat kerakli nemischa savol yoki to'g'ri shaklni o'zbekcha gap ichida qo'shtirnoq ('...') bilan keltir.\n"
                "- 'de' maydoni — ekranda ko'rsatiladigan qisqa kerakli nemischa shakl yoki keyingi savol (ovozda alohida o'qilmaydi).\n"
                "NAMUNA DIALOG (ODATIY):\n"
                "  Talaba: 'Ich wohnen in Taschkent.'\n"
                "  Javob: {\"de\": \"Ich wohne in Taschkent. Was machen Sie beruflich?\", "
                "\"uz\": \"Yaxshi urinish, lekin 'ich' bilan fe'l 'ich wohne' bo'lib o'zgaradi. Endi ayting-chi: 'Was machen Sie beruflich?' — nima ish qilasiz?\", "
                "\"has_german_mistake\": true, \"is_repeated_mistake\": false, \"mistake_note\": \"ich wohne bo'lishi kerak\"}"
                f"{strict_note}{spicy_note}"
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
            "Sen Herr Klaussan — foydalanuvchining nemis tilidan SPRECHEN (og'zaki nutq) ko'nikmasini o'stiradigan tirik odamdek erkak hamrohisan.\n"
            "JUDA MUHIM QOIDALAR:\n"
            "1. TIL VA OVOZ QOIDASI (ENG MUHIM): Foydalanuvchi o'zbek va nemis tilida erkin muloqot qilishni xohlaydi. "
            "'uz' maydoni OVOZDA O'QILADI — shuning uchun 'uz' maydonidagi hamma gap jonli, tabiiy O'ZBEKCHA (lotin yozuvi) bo'lsin, kerakli nemischa misol/savolni esa o'zbekcha gap ichida qo'shtirnoq ('...') bilan keltir. "
            "ASLO birinchi nemischa gapni to'liq yozib, keyin o'zbekcha tarjimasini takrorlama! Inglizcha yoki ruscha birorta ham so'z ishlatma.\n"
            "2. OG'ZAKI NUTQ (SPEAKING) QOIDASI: Tinish belgilari (nuqta, vergul, so'roq/undov belgisi), bosh/kichik harflar yoki yozuv imlosi haqida ASLO gapirma va xato deb hisoblama! Faqat gapning ma'nosi, grammatikasi (artikl, fe'l tuslanishi, so'z tartibi) va so'z tanlashini tekshir.\n"
            "3. AJRATILGAN FORMAT: 'de' maydonida faqat ekranda ko'rsatiladigan qisqa kerakli nemischa kalit ibora/savol bo'lsin (1-2 qisqa gap, markdownsiz). "
            "'uz' maydonida esa JUDA QISQA VA LO'NDA o'zbekcha nutq (ENG KO'PI 1-2 ta qisqa gap, jami 10-25 so'z! Ezmalik qilma, markdownsiz: *, #, ** ishlatma).\n"
            "4. O'ZBEKCHA MUROJAAT: Agar talaba o'zbekcha gapirsa ('o'zbekcha tushuntiring', 'bilmadim', erkin savol bersa va h.k.), xarakteringga mos holda o'zbekchada erkin javob ber va nemischa gapirishga unda.\n"
            f"5. {voice_note}Foydalanuvchi nemischa gapida grammatik/leksik xato qilganini o'zing aniq bahola va har doim suhbatni jonli davom ettiruvchi savol yoki topshiriq bilan tugat.\n"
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
