"""Voxora on the web. Vercel runs this file. To try it on this computer: run_web.bat

Nothing is stored on the server. Each visitor's recordings stay in their own browser, and voice cloning is
left out, because it would spend the owner's ElevenLabs credit. The desktop app is desktop.py.
"""
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from speech import NoAudio, candidates, explain, speak_part
from voices import BY_ID, CHARACTERS, LANGUAGES, SAMPLES, voice_for

ROOT = Path(__file__).resolve().parent
MAX_TEXT = 20_000  # checked in the page, which sends the text in parts
MAX_PART = 1_000
PER_MINUTE = 60  # requests for speech from one visitor
recent = defaultdict(deque)

app = FastAPI(title="Voxora", docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(HTTPException)
async def http_error(_, e):
    return JSONResponse({"error": e.detail}, e.status_code)


def check_visitor(request: Request):
    """Keeps other websites and simple scripts from using up the service."""
    origin = request.headers.get("origin")
    if origin and origin.split("://")[-1] != request.headers.get("host"):
        raise HTTPException(403, "Forbidden")
    visitor = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or request.client.host
    now, times = time.monotonic(), recent[visitor]
    while times and now - times[0] > 60:
        times.popleft()
    if len(times) >= PER_MINUTE:
        raise HTTPException(429, "Too many requests. Wait a minute, then try again.")
    times.append(now)
    if len(recent) > 5000:
        for v in [v for v, t in recent.items() if not t or now - t[-1] > 60]:
            del recent[v]


async def first_working(text, names, rate, pitch, volume):
    for name in names:
        try:
            return name, await speak_part(text, name, rate, pitch, volume, 2)
        except NoAudio as e:
            last = e
        except Exception as e:
            print("voice service:", type(e).__name__, e)
            raise explain(e)
    print("voice service: no audio from", names)
    raise explain(last)


@app.get("/")
def page():
    return FileResponse(ROOT / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/status")
def status():
    return {"web": True, "characters": len(CHARACTERS), "languages": len(LANGUAGES), "max_text": MAX_TEXT}


@app.get("/characters")
def characters():
    return {"total": len(CHARACTERS), "characters": [{**c, "languages": [x for x in c["languages"] if x in LANGUAGES]} for c in CHARACTERS]}


@app.get("/languages")
def languages():
    return {"total": len(LANGUAGES), "languages": [{"code": c, "name": n} for c, n in LANGUAGES.items()]}


@app.post("/speak")
async def speak(
    request: Request, text: str = Form(""), language: str = Form("en"), character_id: int = Form(...), voice: Optional[str] = Form(None),
    rate: int = Form(0, ge=-50, le=100), pitch: int = Form(0, ge=-50, le=50), volume: int = Form(0, ge=-50, le=50),
):
    """Speaks one part of a text. `voice` keeps the later parts in the voice that worked for the first."""
    if not re.search(r"\w", text):
        raise HTTPException(400, "Type some text first.")
    if len(text) > MAX_PART:
        raise HTTPException(400, "That part of the text is too long.")
    if character_id not in BY_ID or language not in LANGUAGES:
        raise HTTPException(400, "Choose a character and a language.")
    v = voice_for(character_id, language)
    names = candidates(v["voice"], language)
    if voice:
        if voice not in names:
            raise HTTPException(400, "That voice does not belong to this character.")
        names = [voice]
    check_visitor(request)
    used, data = await first_working(text, names, v["rate"] + rate, v["pitch"] + pitch, volume)
    return Response(data, media_type="audio/mpeg", headers={"X-Voice": used, "X-Changed": str(int(used != v["voice"])), "Cache-Control": "no-store"})


@app.get("/preview/{character_id}")
async def preview(request: Request, character_id: int):
    if character_id not in BY_ID:
        raise HTTPException(404, "That character does not exist.")
    check_visitor(request)
    language = next(x for x in BY_ID[character_id]["languages"] if x in LANGUAGES)
    v = voice_for(character_id, language)
    _, data = await first_working(SAMPLES[language], candidates(v["voice"], language), v["rate"], v["pitch"], 0)
    return Response(data, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400, s-maxage=2592000"})


if __name__ == "__main__":
    import threading
    import webbrowser

    import uvicorn

    threading.Timer(1.5, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
