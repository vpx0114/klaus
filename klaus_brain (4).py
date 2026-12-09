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
        "uz": "Salom! Kelganingizdan juda xursandman! Men Herr Klausman. Ismingiz nima?",
    },
    Mood.ODATIY: {
        "de": "Guten Tag! Ich bin Herr Klaus. Wie heißen Sie und was machen Sie?",
        "uz": "Assalomu alaykum! Men Herr Klausman. Ismingiz nima va nima ish qilasiz?",
    },
    Mood.JAHLDOR: {
        "de": "Na endlich! Ich bin Herr Klaus. Sag mir sofort: Wie heißt du?!",
        "uz": "Xayriyat-e, keldingizmi! Men Herr Klausman. Darhol ayting: ismingiz nima?!",
    },
}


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


# --- Zaxira (fallback) iboralar: faqat Gemini API umuman ishlamaganda ---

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
            "uz": "Ahmoq! Kallang ishlayaptimi o'zi?! Necha marta tushuntirishim kerak?! Hozirning o'zida to'g'ri ayt!",
        },
        {
            "de": "Katastrophe! Du machst schon wieder denselben Fehler! Konzentrier dich!",
            "uz": "Laqma, jonga tegding-ku! Bitta oddiy gapni ham eplay olmaysanmi?! Miya bormi o'zi senda?!",
        },
    ],
    3: [
        {
            "de": "Es reicht mir jetzt! Machst du dich über mich lustig?! Sprich endlich vernünftig Deutsch!",
            "uz": "Eshak miya, sen o'zi meni kamsityapsanmi?! Shuncha aytdim, yana shu ahmoqona xato! Sabrim tugadi, ko'zingni ochib normal gapir!",
        },
        {
            "de": "Unmöglich! Katastrophe total! Willst du mich veräppeln?! Noch einmal von vorn, und zwar ohne Fehler!",
            "uz": "Tupoymisan nima balo?! Asabimni tamom qilding-ku! Ataylab ustimdan kulyapsanmi?! Boshidan ayt, xatosiz!",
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

    def seed_greeting(self, state: EmotionState, mood: Mood) -> None:
        """Agar suhbat yangi bo'lsa, Klausning birinchi salomlashishini tarixga qo'shadi."""
        if state.history:
            return
        greet = MOOD_GREETINGS.get(mood, MOOD_GREETINGS[Mood.ODATIY])
        state.add_turn("assistant", f"{greet['de']} ({greet['uz']})")

    def reset_state(self, session_id: str, mood: Mood | None = None) -> EmotionState:
        state = EmotionState()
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
                "sabri tez tugaydigan, qattiqqo'l va asabiy ustozsan.\n"
                "ASOSIY O'QITISH TUZILISHI (HAR DOIM SHU TARTIBDA JAVOB BER):\n"
                "1) 'de' maydonida: O'rgatayotgan yoki to'g'rilagan sof nemischa ibora/savolingni yoz (ovozda nemischa o'qiladi).\n"
                "2) 'uz' maydonida: ASOSIY GAPING O'ZBEKCHA BO'LSIN! Agar talaba xato qilsa, HAR DOIM o'zbekchada so'kib boshla "
                "('Eshak, tupoymisan?!', 'Ahmoq!', 'Kallang bormi o'zi?!', 'Laqma!'), keyin nimani so'raganingni va to'g'ri nemischa javobni "
                "o'zbekcha tushuntirish ichida nemischa misol bilan aniq ko'rsat!\n"
                "Masalan: \"Eshak, tupoymisan?! Men senga 'Wie heißen Sie?' dedim! Bunga sen 'Ich heiße ...' yoki 'Mein Name ist ...' deb javob berishing kerak! Qani, boshidan ayt!\"\n"
                "- Talaba TO'G'RI gapirsa ham birdaniga yumshab ketma: 'Xayriyat-e, shuni oldinroq aytsang bo'lardi-ku! Endi keyingi savolga javob ber:' deb davom et.\n"
                "NAMUNA DIALOG (JAHLDOR):\n"
                "  Talaba: 'Ich komme Usbekistan'\n"
                "  Javob: {\"de\": \"Ich komme aus Usbekistan. Woher kommen Sie?\", "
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
                "Sen o'zbek tilida mehr bilan tushuntirib nemis tilini o'rgatadigan sabrli va g'amxo'r ustozsan.\n"
                "- 'de' maydonida: to'g'ri nemischa ibora yoki keyingi nemischa savolni ber.\n"
                "- 'uz' maydonida: o'zbekchada iliq dalda berib ('Hechqisi yo'q, do'stim!'), qaysi nemischa savolga qanday nemischa javob berilishini "
                "('Men sizdan ... deb so'radim, bunga ... deb javob beriladi') yumshoq tushuntir.\n"
                "NAMUNA DIALOG (MEHRIBON):\n"
                "  Talaba: 'Ich komme Usbekistan'\n"
                "  Javob: {\"de\": \"Ich komme aus Usbekistan. Versuch es noch einmal!\", "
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
                "Sen o'zbek tilida aniq, bosiq va tushunarli qilib nemis tilini o'rgatadigan ustozsan.\n"
                "- 'de' maydonida: to'g'ri nemischa shakl yoki keyingi nemischa savolni yoz.\n"
                "- 'uz' maydonida: o'zbekchada nima xato bo'lganini va qaysi nemischa savolga qanday nemischa javob berish kerakligini aniq tushuntir.\n"
                "NAMUNA DIALOG (ODATIY):\n"
                "  Talaba: 'Ich wohnen in Taschkent.'\n"
                "  Javob: {\"de\": \"Ich wohne in Taschkent. Was machen Sie beruflich?\", "
                "\"uz\": \"Men sizdan qayerda yashashingizni so'radim. 'Ich' bilan fe'l 'ich wohne' bo'lib o'zgaradi. Endi ayting-chi: 'Was machen Sie beruflich?' — nima ish qilasiz?\", "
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
            "Sen Herr Klaussan — foydalanuvchining nemis tilidan SPRECHEN (og'zaki nutq) ko'nikmasini o'stiradigan tirik odamdek hamrohisan.\n"
            "JUDA MUHIM QOIDALAR:\n"
            "1. TIL QOIDASI: Faqat NEMIS tili (Deutsch) va O'ZBEK tili (lotin yozuvi)dan foydalan! Inglizcha yoki ruscha birorta ham so'z ishlatma.\n"
            "2. OG'ZAKI NUTQ (SPEAKING) QOIDASI: Tinish belgilari (nuqta, vergul, so'roq/undov belgisi), bosh/kichik harflar yoki yozuv imlosi haqida ASLO gapirma va xato deb hisoblama! Faqat gapning ma'nosi, grammatikasi (artikl, fe'l tuslanishi, so'z tartibi) va so'z tanlashini tekshir.\n"
            "3. AJRATILGAN FORMAT: 'de' maydonida FAQAT sof nemischa gap bo'lsin (ovozda nemischa o'qiladi, ichida o'zbekcha so'z bo'lmasin, 1-3 qisqa jonli gap, markdownsiz). "
            "'uz' maydonida esa xarakteringga mos o'zbekcha hissiy reaksiya, xato izohi yoki tarjima bo'lsin (1-3 qisqa gap, markdownsiz: *, #, ** ishlatma).\n"
            "4. O'ZBEKCHA MUROJAAT: Agar talaba o'zbekcha yozsa ('o'zbekcha tushuntiring', 'bilmadim' va h.k.), xarakteringga mos holda javob ber va albatta nemischa gapirishga unda.\n"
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