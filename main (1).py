from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field
import edge_tts

from gemini_klaus import GeminiKlausClient
from klaus_brain import HerrKlausBrain, Mood

app = FastAPI(title="Herr Klaus Brain, Gemini & TTS Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

brain = HerrKlausBrain()
gemini_client = GeminiKlausClient()


class ReactRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=100)
    text: str = Field(..., min_length=1, max_length=1000)
    mood: str = Field(default="auto")
    expected_answer: str | None = Field(default=None, max_length=500)
    is_mistake: bool | None = Field(default=None)
    use_gemini: bool = Field(default=True)


async def synthesize(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    volume: str = "+0%",
) -> bytes:
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=rate,
        pitch=pitch,
        volume=volume,
    )
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


@app.get("/health")
def health():
    return {
        "ok": True,
        "engine": "Herr Klaus Brain v3",
        "gemini_connected": gemini_client.is_enabled,
    }


@app.post("/react")
def react(payload: ReactRequest):
    """Foydalanuvchi gapi yoki xatosiga Herr Klausning jonli reaksiyasi + ovoz parametrlari."""
    state = brain.get_state(payload.session_id)
    requested_mood = Mood(payload.mood) if payload.mood in {m.value for m in Mood} else None
    signal = brain.detect_signal(
        user_text=payload.text,
        state=state,
        expected_answer=payload.expected_answer,
        is_mistake=payload.is_mistake,
    )
    brain.update_emotion(state, signal, payload.text, requested_mood)
    active_mood = requested_mood or state.effective_mood()

    gemini_reply: str | None = None
    if payload.use_gemini and gemini_client.is_enabled:
        system_prompt = brain.build_gemini_system_prompt(state, active_mood, signal)
        gemini_reply = gemini_client.generate_reply(
            system_prompt=system_prompt,
            user_text=payload.text,
            expected_answer=payload.expected_answer,
        )

    reply_text = (
        gemini_reply
        if gemini_reply
        else brain.pick_fallback_response(active_mood, signal, state, payload.text)
    )
    prosody = brain.compute_prosody(active_mood, state=state)
    tts_url = (
        f"/tts?text={quote(reply_text)}&mood={active_mood.value}"
        f"&session_id={quote(payload.session_id)}"
    )

    return {
        "session_id": payload.session_id,
        "source": "gemini" if gemini_reply else "local_brain",
        "mood": active_mood.value,
        "signal": signal.value,
        "reply": reply_text,
        "prosody": prosody,
        "tts_url": tts_url,
        "emotion": state.to_dict(),
    }


@app.get("/prompt/{session_id}")
def get_prompt(session_id: str, mood: str = Query("auto")):
    """Herr Klausning joriy hissiy holati uchun Gemini system promptini olish."""
    state = brain.get_state(session_id)
    active_mood = Mood(mood) if mood in {m.value for m in Mood} else state.effective_mood()
    return {
        "session_id": session_id,
        "mood": active_mood.value,
        "system_prompt": brain.build_gemini_system_prompt(
            state=state,
            mood=active_mood,
            signal=brain.detect_signal("", state),
        ),
        "prosody": brain.compute_prosody(active_mood, state=state),
        "emotion": state.to_dict(),
    }


@app.get("/state/{session_id}")
def get_state(session_id: str):
    return brain.get_state(session_id).to_dict()


@app.post("/reset/{session_id}")
def reset_state(session_id: str):
    return brain.reset_state(session_id).to_dict()


@app.get("/tts")
async def tts(
    text: str = Query(..., min_length=1, max_length=1000),
    mood: str = Query("odatiy"),
    session_id: str | None = Query(None),
    intensity: int | None = Query(None, ge=1, le=3),
    anger: int | None = Query(None, ge=0, le=100),
):
    clean_text = text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Empty text")

    active_mood = Mood(mood) if mood in {m.value for m in Mood} else Mood.ODATIY
    state = brain.get_state(session_id) if session_id else None
    prosody = brain.compute_prosody(
        active_mood,
        state=state,
        intensity=intensity,
        anger_override=anger,
    )

    try:
        audio = await synthesize(
            clean_text,
            prosody["voice"],
            prosody["rate"],
            prosody["pitch"],
            prosody["volume"],
        )
    except Exception:
        audio = await synthesize(
            clean_text,
            "de-DE-ConradNeural",
            prosody["rate"],
            prosody["pitch"],
        )

    if not audio:
        raise HTTPException(status_code=502, detail="No audio generated")

    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={
            "Cache-Control": "public, max-age=86400",
            "X-Klaus-Voice-Tier": prosody["tier"],
        },
    )