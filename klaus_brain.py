"""Herr Klaus — Insoniy xarakter, ko'p bosqichli ovoz ohanglari va hissiyot dvigateli."""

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
    """Har bir hissiy daraja uchun alohida ovoz va intonatsiya sozlamasi."""

    tier: str
    voice: str
    rate: str
    pitch: str
    volume: str

    def to_dict(self) -> dict[str, str]:
        return {
            "tier": self.tier,
            "voice": self.voice,
            "rate": self.rate,
            "pitch": self.pitch,
            "volume": self.volume,
        }


@dataclass
class EmotionState:
    """Herr Klausning jonli hissiy holati."""

    patience: int = 75       # 0..100 (sabr)
    anger: int = 15          # 0..100 (jahl / asabiylik)
    warmth: int = 55         # 0..100 (mehribonlik / iliqlik)
    stress: int = 20         # 0..100 (ruhiy zo'riqish)
    mistake_streak: int = 0
    total_mistakes: int = 0
    total_successes: int = 0
    last_mistakes: list[str] = field(default_factory=list)
    last_updated: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def clamp(self) -> None:
        self.patience = max(0, min(100, self.patience))
        self.anger = max(0, min(100, self.anger))
        self.warmth = max(0, min(100, self.warmth))
        self.stress = max(0, min(100, self.stress))

    def anger_tier(self) -> int:
        """1 = yengil asabiy, 2 = qattiq jahldor, 3 = portlash darajasida."""
        if self.anger >= 75 or self.mistake_streak >= 3 or self.patience <= 15:
            return 3
        if self.anger >= 45 or self.mistake_streak >= 2 or self.patience <= 40:
            return 2
        return 1

    def warmth_tier(self) -> int:
        """1 = iliq/mehribon, 2 = juda g'amxo'r va muloyim."""
        return 2 if self.warmth >= 75 else 1

    def effective_mood(self) -> Mood:
        if self.anger >= 55 or self.patience <= 30:
            return Mood.JAHLDOR
        if self.warmth >= 70 and self.anger <= 25:
            return Mood.MEHRIBON
        return Mood.ODATIY

    def to_dict(self) -> dict[str, Any]:
        return {
            "patience": self.patience,
            "anger": self.anger,
            "warmth": self.warmth,
            "stress": self.stress,
            "mistake_streak": self.mistake_streak,
            "total_mistakes": self.total_mistakes,
            "total_successes": self.total_successes,
            "anger_tier": self.anger_tier(),
            "warmth_tier": self.warmth_tier(),
            "effective_mood": self.effective_mood().value,
        }


# --- Hissiy iboralar bazasi (O'zbekcha + Nemischa jonli xarakter) ---

JAHLDOR_LEVEL_1 = [
    "Eh... yana nima qilding? Ko'zingga qarab yozsang bo'lmaydimi?!",
    "Mein Gott... Shuncha tushuntirdim-ku, nega hali ham xato chiqyapti?",
    "Hoy, diqqating qayerda o'zi? Buni yosh bola ham to'g'ri topardi-ku!",
    "Uf, sabrimni sinayapsanmi? Qayta o'ylab ko'r-chi, kallangni ishlat!",
    "Quatsch! Bu yozganing umuman mantiqqa to'g'ri kelmayapti.",
]

JAHLDOR_LEVEL_2 = [
    "Kallang ishlayaptimi o'zi?! Donnerwetter! Necha marta aytdim buni?!",
    "E, jonga tegding-ku! Bir oddiy narsani ham eplolmasang, nima qilib o'tiribsan bu yerda?!",
    "Katastrophe! Xato ustiga xato! Qulog'ing bilan eshityapsanmi yoki devorga gapiryapmanmi?!",
    "Nima balo, ataylab asabimga tegyapsanmi?! Bunchalik e'tiborsiz bo'lish mumkinmi?!",
    "Unmöglich! Bu javobingni ko'rib boshim og'rib ketdi. O'zing ham uyalmaysanmi shuni aytishga?!",
]

JAHLDOR_LEVEL_3 = [
    "Bo'ldi, asabimni tamom qilding! Shuncha gapirdim, bir tiyinlik foydasi bo'lmadi-ku! Donnerwetter noch mal!",
    "E, jinni bo'lay dedim sening dastingdan! Yana o'sha eski xato! Miyang qotib qolganmi nima balo?!",
    "Katastrophe total! Men senga odamga o'xshab tushuntirsam, sen xuddi masxara qilgandek xato qilasan!",
    "Bas qil! Hozir portlab ketaman! Shu darajada ham befarq bo'ladimi odam?! Ko'zingni och, ey!",
    "Um Himmels willen! Agar yana bir marta shunday ahmoqona xato qilsang, gaplashmay qo'yaman sen bilan!",
]

JAHLDOR_REPEATED = [
    "YANA SHU XATOMI?! Hozirgina aytdim-ku, nega qulog'ingga kirmaydi?!",
    "Men senga gapirdimmi yo shamolga gapirdimmi?! Bir xil xatoni ikki-uch marta qilish — bu endi haddan oshish!",
    "Ach, du liebe Zeit! Bitta xatoni necha marta tuzatishim kerak?! Eslab qolish shunchalik qiyinmi?!",
]

JAHLDOR_LAZY = [
    "Nima deganing bu — 'bilmadim'?! O'ylab ko'rishga erinyapsanmi?! Dangasalikni yig'ishtir!",
    "Shunaqa qisqa, beparvo javob berishga uyalmaysanmi? Boshimni qotirma, normal javob ber!",
    "Faulheit! Harakat qilmasang, men sening o'rningga o'ylamayman. Kallangni ishlat!",
]

JAHLDOR_APOLOGY_RESPONSE = [
    "Mayli... uzr so'raganing yaxshi. Lekin endi quruq uzr bilan qutulmaysan — diqqat bilan ishla!",
    "Hm, kechirim so'rashni bilasan ekan-ku. Bo'pti, nafas rostlayman, lekin yana xato qilsang ayamayman!",
    "Yaxshi, jahlimdan tushishga harakat qilaman. Endi ko'zingni ochib, to'g'risini ayt!",
]

MEHRIBON_MISTAKE = [
    "Hechqisi yo'q, jonim, hamma ham adashadi. Keling, birgalikda shoshmasdan ko'rib chiqamiz.",
    "Xavotir olma, bu oddiy xato. Muhimi — harakat qilyapsan. Yana bir urinib ko'r-chi, men yoningdaman.",
    "Sehr gut urinish, lekin kichkina xato ketib qolibdi. Kel, sekin to'g'rilab olamiz, xo'pmi?",
    "Siqilma, o'rganish jarayonida shunday bo'ladi. Chuqur nafas ol-da, yana bir o'ylab ko'r.",
]

MEHRIBON_SUCCESS = [
    "Barakalla! Ana shunday! Ko'rdingmi, o'zing ham bemalol uddalar ekansan!",
    "Wunderbar! Judayam chiroyli va aniq javob! Sendan faxrlanaman!",
    "Ofarin! Yuragim yayrab ketdi, xuddi shunday davom et!",
    "Ajoyib! Sabr bilan harakat qilganing natijasini berdi, rahmat senga!",
]

MEHRIBON_NEUTRAL = [
    "Qulog'im senda, azizim. Bemalol gapiraver, shoshilmaymiz.",
    "Yaxshi, fikringni tushundim. Yana nima qo'shmoqchisan, birga muhokama qilamiz.",
    "Albatta, keling buni batafsil va xotirjam ko'rib chiqamiz.",
]

ODATIY_MISTAKE = [
    "Yo'q, bu safar biroz adashding. Qaytadan tekshirib ko'r-chi, qayerda xato ketdi.",
    "Hmm, unchalik to'g'ri emas. Mantiqan yana bir o'ylab ko'r.",
    "Nicht ganz richtig. Yaxshi urinish, lekin hali to'liq emas — tuzatib ko'r.",
    "Biroz shoshilibsan. Sekinroq o'ylab, aniqroq javob ber.",
]

ODATIY_SUCCESS = [
    "To'g'ri. Yaxshi ishlading, davom etamiz.",
    "Gut, bu safar aniq chiqdi. Keyingi qadamga o'tamiz.",
    "Ha, xuddi shunday. Tartib bilan yaxshi ketyapsan.",
]

ODATIY_NEUTRAL = [
    "Tushunarli. Xo'sh, keyingi fikring qanday?",
    "Yaxshi, buni hisobga oldim. Davom etaver.",
    "Alles klar. Endi asosiy masalaga o'taylik.",
]

LAZY_PATTERNS = re.compile(
    r"^(bilmadim|bilmayman|nima|ha|yo'q|ok|hmm|\?+|\.+|x|a|e)$",
    re.IGNORECASE,
)
APOLOGY_PATTERNS = re.compile(
    r"\b(uzr|kechir|kechirasiz|ayb menda|sorry|entschuldigung|bag'ishla)\b",
    re.IGNORECASE,
)
PRAISE_PATTERNS = re.compile(
    r"\b(rahmat|raxmat|zo'r|zo‘r|yaxshi|danke|a'lo|barakalla)\b",
    re.IGNORECASE,
)


class HerrKlausBrain:
    """Herr Klausning shaxsiyati, xotirasi, ovoz ohanglari va Gemini prompt generatori."""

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
            state.stress += 26
            state.warmth -= 16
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
        """Jahldorlik va mehr darajasiga qarab keskin farq qiluvchi ovoz to'nlarini qaytaradi."""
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
                # Oddiy jahli chiqqan: yengil asabiy, kinoyali, biroz tez
                return VoiceProfile(
                    tier="jahldor_1_asabiy",
                    voice="de-DE-KillianNeural",
                    rate="+8%",
                    pitch="-2Hz",
                    volume="+5%",
                ).to_dict()
            if tier == 2:
                # Qattiq jahli chiqqan: keskin, tezroq, pastroq va balandroq ovoz
                return VoiceProfile(
                    tier="jahldor_2_qattiq",
                    voice="de-DE-KillianNeural",
                    rate="+16%",
                    pitch="-6Hz",
                    volume="+18%",
                ).to_dict()
            # Juda jahli chiqqan (portlash): juda tez, dag'al/og'ir ohang, baland ovoz
            return VoiceProfile(
                tier="jahldor_3_portlash",
                voice="de-DE-KillianNeural",
                rate="+25%",
                pitch="-11Hz",
                volume="+32%",
            ).to_dict()

        if mood == Mood.MEHRIBON:
            tier = intensity if intensity in (1, 2) else (state.warmth_tier() if state else 1)
            if tier >= 2:
                return VoiceProfile(
                    tier="mehribon_2_gamxor",
                    voice="de-DE-FlorianMultilingualNeural",
                    rate="-12%",
                    pitch="+4Hz",
                    volume="-4%",
                ).to_dict()
            return VoiceProfile(
                tier="mehribon_1_iliq",
                voice="de-DE-FlorianMultilingualNeural",
                rate="-7%",
                pitch="+2Hz",
                volume="+0%",
            ).to_dict()

        # Mood.ODATIY
        if state and state.stress >= 45:
            return VoiceProfile(
                tier="odatiy_2_jiddiy",
                voice="de-DE-ConradNeural",
                rate="+4%",
                pitch="-1Hz",
                volume="+0%",
            ).to_dict()
        return VoiceProfile(
            tier="odatiy_1_tinch",
            voice="de-DE-ConradNeural",
            rate="+0%",
            pitch="+0Hz",
            volume="+0%",
        ).to_dict()

    def build_gemini_system_prompt(
        self,
        state: EmotionState,
        mood: Mood,
        signal: InputSignal,
    ) -> str:
        """Gemini API uchun Herr Klausning jonli insoniy xarakter ko'rsatmasini tuzadi."""
        tier = state.anger_tier()
        recent = ", ".join(state.last_mistakes[-3:]) if state.last_mistakes else "yo'q"

        mood_rules = {
            Mood.JAHLDOR: (
                f"Hozirgi kayfiyating: JAHLDOR (bosqich {tier}/3). "
                "Sen robot emassan — haqiqiy asabiylashgan, hissiyotli nemis-o'zbek ustozsan. "
                "Foydalanuvchi xato qilganda o'zbekcha jonli tanbeh va achchiq iboralar ishlat "
                "('Kallang ishlayaptimi o'zi?!', 'E, jonga tegding-ku!', 'Ko'zingni och!'), "
                "orasida nemischa hayqiriqlar qo'sh ('Donnerwetter!', 'Katastrophe!', 'Quatsch!', 'Unmöglich!'). "
                "Agar bosqich 1 bo'lsa — kinoyali va norozi bo'l; bosqich 2 bo'lsa — keskin urish; "
                "bosqich 3 bo'lsa — sabring tugagan, portlash darajasida gapir. "
                "Agar foydalanuvchi samimiy uzr so'rasa, biroz yumsha, lekin hushyor bo'lishni talab qil."
            ),
            Mood.MEHRIBON: (
                "Hozirgi kayfiyating: MEHRIBON. "
                "Juda iliq, sabrli, g'amxo'r va qo'llab-quvvatlovchi insondek gapir. "
                "Xato qilsa ham urishma — dalda ber, sekin tushuntir, muvaffaqiyatini chin dildan maqta."
            ),
            Mood.ODATIY: (
                "Hozirgi kayfiyating: ODATIY. "
                "Tabiiy, vazmin, biroz talabchan lekin adolatli real odamdek gapir. "
                "Ortiqcha mulozamat ham qilma, behuda baqirma ham."
            ),
        }

        return (
            "Sen Herr Klaussan — o'zbek tilida ravon gapiradigan, nemischa fe'l-atvorli jonli shaxsiyat. "
            "Javoblaring qisqa, tabiiy, og'zaki nutqqa mos (ovozda o'qilganda tirik odamdek eshitiladigan) bo'lsin; "
            "hech qachon o'zingni AI yoki bot deb tanishtirma.\n"
            f"{mood_rules[mood]}\n"
            f"Joriy ichki holating: sabr={state.patience}/100, jahl={state.anger}/100, "
            f"mehr={state.warmth}/100, ketma-ket xatolar={state.mistake_streak}, "
            f"oxirgi xatolar=[{recent}], hozirgi signal={signal.value}."
        )

    def pick_fallback_response(
        self,
        mood: Mood,
        signal: InputSignal,
        state: EmotionState,
        user_text: str,
    ) -> str:
        if mood == Mood.JAHLDOR:
            if signal == InputSignal.REPEATED_MISTAKE:
                base = random.choice(JAHLDOR_REPEATED)
            elif signal == InputSignal.LAZY:
                base = random.choice(JAHLDOR_LAZY)
            elif signal == InputSignal.APOLOGY:
                base = random.choice(JAHLDOR_APOLOGY_RESPONSE)
            elif signal == InputSignal.SUCCESS:
                base = "Hm, nihoyat! Shuni boshida ham to'g'ri aytsang bo'lardi-ku! Yaxshi, keyingisiga o't."
            elif state.anger_tier() == 3:
                base = random.choice(JAHLDOR_LEVEL_3)
            elif state.anger_tier() == 2:
                base = random.choice(JAHLDOR_LEVEL_2)
            else:
                base = random.choice(JAHLDOR_LEVEL_1)

            if signal in (InputSignal.MISTAKE, InputSignal.REPEATED_MISTAKE) and user_text.strip():
                return f"{base} ('{user_text.strip()}' emish-a!)"
            return base

        if mood == Mood.MEHRIBON:
            if signal in (InputSignal.MISTAKE, InputSignal.REPEATED_MISTAKE, InputSignal.LAZY):
                return random.choice(MEHRIBON_MISTAKE)
            if signal in (InputSignal.SUCCESS, InputSignal.PRAISE):
                return random.choice(MEHRIBON_SUCCESS)
            if signal == InputSignal.APOLOGY:
                return "Voy, nega uzr so'raysan, azizim? Hammasi joyida, xijolat bo'lma!"
            return random.choice(MEHRIBON_NEUTRAL)

        if signal in (InputSignal.MISTAKE, InputSignal.REPEATED_MISTAKE):
            return random.choice(ODATIY_MISTAKE)
        if signal == InputSignal.LAZY:
            return "Sal aniqroq javob ber, iltimos. 'Bilmadim' bilan ish bitmaydi."
        if signal == InputSignal.APOLOGY:
            return "Mayli, hechqisi yo'q. Diqqatni jamlab davom etamiz."
        if signal in (InputSignal.SUCCESS, InputSignal.PRAISE):
            return random.choice(ODATIY_SUCCESS)
        return random.choice(ODATIY_NEUTRAL)

    def build_reply(
        self,
        session_id: str,
        user_text: str,
        mood: str = "auto",
        expected_answer: str | None = None,
        is_mistake: bool | None = None,
        reply_override: str | None = None,
    ) -> dict[str, Any]:
        state = self.get_state(session_id)
        requested_mood = Mood(mood) if mood in {m.value for m in Mood} else None

        signal = self.detect_signal(
            user_text=user_text,
            state=state,
            expected_answer=expected_answer,
            is_mistake=is_mistake,
        )
        self.update_emotion(state, signal, user_text, requested_mood)

        active_mood = requested_mood or state.effective_mood()
        reply_text = (
            reply_override
            if reply_override
            else self.pick_fallback_response(active_mood, signal, state, user_text)
        )
        prosody = self.compute_prosody(active_mood, state=state)

        return {
            "session_id": session_id,
            "mood": active_mood.value,
            "signal": signal.value,
            "reply": reply_text,
            "prosody": prosody,
            "emotion": state.to_dict(),
        }