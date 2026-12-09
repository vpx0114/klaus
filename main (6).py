from pathlib import Path
import os
from urllib.parse import quote

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field
import edge_tts

from gemini_klaus import GeminiKlausClient
from klaus_brain import HerrKlausBrain, InputSignal, Mood


def _load_dotenv() -> None:
    env_path = Path(".env")
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


_load_dotenv()

app = FastAPI(title="Herr Klaus Sprechen, Brain & TTS Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Eski main.py bilan to'liq mos erkak ovozlar bazasi
VOICES = {
    "jahldor": ("de-DE-KillianNeural", "+17%", "-6Hz"),
    "odatiy": ("de-DE-ConradNeural", "+0%", "+0Hz"),
    "mehribon": ("de-DE-FlorianMultilingualNeural", "-11%", "+3Hz"),
}

brain = HerrKlausBrain()
gemini_client = GeminiKlausClient()


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=100)
    text: str = Field(..., min_length=1, max_length=1000)
    mood: str = Field(default="auto")
    level: str | None = Field(default=None, max_length=10)
    topic: str | None = Field(default=None, max_length=120)
    phrases: list[str] | None = Field(default=None)
    expected_answer: str | None = Field(default=None, max_length=500)
    is_mistake: bool | None = Field(default=None)
    spicy: bool = Field(default=False)
    via_voice: bool = Field(default=False)
    use_gemini: bool = Field(default=True)


async def synthesize(text: str, voice: str, rate: str, pitch: str) -> bytes:
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


@app.get("/health")
def health():
    return {
        "ok": True,
        "engine": "Herr Klaus Sprechen Brain v6",
        "gemini_connected": gemini_client.is_enabled,
        "model": gemini_client.model,
    }


def _handle_sprechen_turn(
    payload: ChatRequest,
    x_gemini_api_key: str | None = None,
) -> dict:
    state = brain.get_state(payload.session_id)
    if payload.level:
        state.level = payload.level.strip()
    if payload.topic:
        state.topic = payload.topic.strip()

    requested_mood = Mood(payload.mood) if payload.mood in {m.value for m in Mood} else None
    brain.sync_mood_baseline(state, requested_mood)
    active_mood = requested_mood or state.effective_mood()
    brain.seed_greeting(state, active_mood)

    pre_signal = brain.detect_signal(
        user_text=payload.text,
        state=state,
        expected_answer=payload.expected_answer,
        is_mistake=payload.is_mistake,
    )

    gemini_result = None
    fallback_reason = ""
    if payload.use_gemini:
        if gemini_client.is_enabled or x_gemini_api_key:
            system_prompt = brain.build_gemini_system_prompt(
                state=state,
                mood=active_mood,
                signal=pre_signal,
                spicy=payload.spicy,
                via_voice=payload.via_voice,
                phrases=payload.phrases,
            )
            gemini_result = gemini_client.generate_sprechen_turn(
                system_prompt=system_prompt,
                user_text=payload.text,
                history=state.history,
                api_key_override=x_gemini_api_key,
                via_voice=payload.via_voice,
            )
            if gemini_result is None:
                fallback_reason = "gemini_error"
        else:
            fallback_reason = "no_api_key"
    else:
        fallback_reason = "use_gemini_false"

    final_signal = pre_signal
    mistake_note = ""
    if gemini_result is not None:
        de_text = gemini_result["de"]
        uz_text = gemini_result["uz"]
        reply_text = de_text
        mistake_note = gemini_result["mistake_note"]
        if payload.is_mistake is None and payload.expected_answer is None:
            if gemini_result["has_german_mistake"]:
                normalized = payload.text.strip().lower()
                is_rep = (
                    gemini_result.get("is_repeated_mistake", False)
                    or normalized in state.last_mistakes[-3:]
                    or state.mistake_streak >= 1
                )
                final_signal = (
                    InputSignal.REPEATED_MISTAKE if is_rep else InputSignal.MISTAKE
                )
            elif pre_signal == InputSignal.NEUTRAL:
                final_signal = InputSignal.SUCCESS
    else:
        fb = brain.pick_fallback_response(active_mood, pre_signal, state)
        de_text = fb["de"]
        uz_text = fb["uz"]
        reply_text = de_text

    brain.update_emotion(
        state=state,
        signal=final_signal,
        user_text=payload.text,
        requested_mood=requested_mood,
        spicy=payload.spicy,
        mistake_note=mistake_note,
    )
    history_assistant = uz_text.strip() if (uz_text and uz_text.strip()) else de_text
    state.add_turn("user", payload.text)
    state.add_turn("assistant", history_assistant)

    effective_after = requested_mood or state.effective_mood()
    prosody = brain.compute_prosody(effective_after, state=state)
    # Ovozda faqat o'zbekcha nutq (ichidagi kerakli nemischa iboralar bilan) o'qiladi;
    # birinchi nemischasini, keyin o'zbekchasini takrorlab o'qimaydi.
    spoken_text = uz_text.strip() if (uz_text and uz_text.strip()) else de_text
    tts_url = (
        f"/tts?text={quote(spoken_text)}&mood={effective_after.value}"
        f"&session_id={quote(payload.session_id)}&tier={quote(prosody['tier'])}"
        f"&bilingual={'true' if uz_text else 'false'}"
    )

    return {
        "session_id": payload.session_id,
        "source": "gemini" if gemini_result is not None else "local_fallback",
        "fallback_reason": fallback_reason,
        "error_detail": gemini_client.last_error if gemini_result is None else "",
        "mood": effective_after.value,
        "signal": final_signal.value,
        "de": de_text,
        "uz": uz_text,
        "reply": reply_text,
        "mistake_note": mistake_note,
        "prosody": prosody,
        "tts_url": tts_url,
        "emotion": state.to_dict(),
    }


@app.post("/chat")
def chat(
    payload: ChatRequest,
    x_gemini_api_key: str | None = Header(default=None),
):
    """Nemis tili Sprechen bo'yicha erkin AI suhbat endpointi."""
    return _handle_sprechen_turn(payload, x_gemini_api_key=x_gemini_api_key)


@app.post("/react")
def react(
    payload: ChatRequest,
    x_gemini_api_key: str | None = Header(default=None),
):
    """/chat bilan bir xil ishlaydigan moslashuvchan endpoint."""
    return _handle_sprechen_turn(payload, x_gemini_api_key=x_gemini_api_key)


@app.get("/prompt/{session_id}")
def get_prompt(session_id: str, mood: str = Query("auto")):
    state = brain.get_state(session_id)
    active_mood = Mood(mood) if mood in {m.value for m in Mood} else state.effective_mood()
    return {
        "session_id": session_id,
        "mood": active_mood.value,
        "system_prompt": brain.build_gemini_system_prompt(
            state=state,
            mood=active_mood,
            signal=InputSignal.NEUTRAL,
        ),
        "prosody": brain.compute_prosody(active_mood, state=state),
        "emotion": state.to_dict(),
    }


@app.get("/state/{session_id}")
def get_state(session_id: str):
    return brain.get_state(session_id).to_dict()


@app.post("/reset/{session_id}")
def reset_state(session_id: str, mood: str = Query("auto")):
    requested_mood = Mood(mood) if mood in {m.value for m in Mood} else None
    return brain.reset_state(session_id, mood=requested_mood).to_dict()


@app.get("/tts")
async def tts(
    text: str = Query(..., min_length=1, max_length=2000),
    mood: str = Query("odatiy"),
    session_id: str | None = Query(None),
    intensity: int | None = Query(None, ge=1, le=3),
    anger: int | None = Query(None, ge=0, le=100),
    bilingual: bool = Query(False),
    x_gemini_api_key: str | None = Header(default=None),
):
    clean_text = text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Empty text")

    if bilingual and (gemini_client.is_enabled or x_gemini_api_key):
        gem_audio = gemini_client.synthesize_bilingual_tts(
            text=clean_text,
            mood=mood,
            api_key_override=x_gemini_api_key,
        )
        if gem_audio is not None:
            wav_bytes, mime_type = gem_audio
            return Response(
                content=wav_bytes,
                media_type=mime_type,
                headers={
                    "Cache-Control": "public, max-age=86400",
                    "X-Klaus-Voice": f"gemini-{mood}",
                },
            )

    if session_id or intensity is not None or anger is not None:
        active_mood = Mood(mood) if mood in {m.value for m in Mood} else Mood.ODATIY
        state = brain.get_state(session_id) if session_id else None
        prosody = brain.compute_prosody(
            active_mood,
            state=state,
            intensity=intensity,
            anger_override=anger,
        )
        voice, rate, pitch = prosody["voice"], prosody["rate"], prosody["pitch"]
        tier = prosody["tier"]
    else:
        voice, rate, pitch = VOICES.get(mood, VOICES["odatiy"])
        tier = mood

    try:
        audio = await synthesize(clean_text, voice, rate, pitch)
    except Exception:
        # Har qanday holatda ham faqat erkak Conrad ovoziga tushadi
        audio = await synthesize(clean_text, "de-DE-ConradNeural", "+0%", "+0Hz")

    if not audio:
        raise HTTPException(status_code=502, detail="No audio generated")

    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={
            "Cache-Control": "public, max-age=86400",
            "X-Klaus-Voice": voice,
            "X-Klaus-Voice-Tier": tier,
        },
    )