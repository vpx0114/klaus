from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import edge_tts

app = FastAPI(title="Herr Klaus TTS Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

VOICES = {
    "jahldor": ("de-DE-KillianNeural", "+12%", "-4Hz"),
    "odatiy": ("de-DE-ConradNeural", "+0%", "+0Hz"),
    "mehribon": ("de-DE-FlorianMultilingualNeural", "-8%", "+2Hz"),
}


async def synthesize(text: str, voice: str, rate: str, pitch: str) -> bytes:
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/tts")
async def tts(
    text: str = Query(..., min_length=1, max_length=1000),
    mood: str = Query("odatiy"),
):
    clean_text = text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Empty text")

    voice, rate, pitch = VOICES.get(mood, VOICES["odatiy"])
    try:
        audio = await synthesize(clean_text, voice, rate, pitch)
    except Exception:
        audio = await synthesize(clean_text, "de-DE-ConradNeural", rate, pitch)

    if not audio:
        raise HTTPException(status_code=502, detail="No audio generated")

    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={"Cache-Control": "public, max-age=86400"},
    )