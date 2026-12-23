"""Voxora on the web. Vercel runs this file. To try it on this computer: run_web.bat

Nothing is stored on the server. Each visitor's recordings stay in their own browser, and voice cloning is
left out, because it would spend the owner's ElevenLabs credit. The desktop app is desktop.py.
"""
import hashlib
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as AnyHTTPException

from speech import candidates, explain, with_backups
from speech import speak as say
from voices import BY_ID, CHARACTERS, LANGUAGES, SAMPLES, voice_for

ROOT = Path(__file__).resolve().parent
ADDRESS = "https://voxora-voice-generator.vercel.app"
REPO = "https://github.com/AadiMalik666/Voxora-Voice-Generator"
MAX_TEXT = 20_000  # checked in the page, which sends the text in parts
MAX_PART = 1_000
PER_MINUTE = 90  # requests for speech from one visitor
recent = defaultdict(deque)

app = FastAPI(title="Voxora", docs_url=None, redoc_url=None, openapi_url=None)


# ------------------------------------------------------------------- the pages
# Each file in site/ starts with a title line and a description line. The rest goes into layout.html.
FILES = {"site.css": "text/css", "site.js": "text/javascript", "favicon.svg": "image/svg+xml", "og.png": "image/png"}
VERSION = hashlib.sha256(b"".join((ROOT / "site" / f).read_bytes() for f in FILES)).hexdigest()[:10]


def build(name, path):
    title, description, body = (ROOT / "site" / f"{name}.html").read_text("utf-8").split("\n", 2)
    html = (ROOT / "site" / "layout.html").read_text("utf-8").replace("{{main}}", body)
    for key, value in {"title": title, "description": description, "path": path, "site": ADDRESS, "repo": REPO, "v": VERSION}.items():
        html = html.replace("{{" + key + "}}", value)
    return html


PAGES = {path: build(name, path) for path, name in {"/": "home", "/voices": "voices", "/guide": "guide", "/about": "about", "/privacy": "privacy"}.items()}
NOT_FOUND = build("404", "/")


def add_page(path):
    app.add_api_route(path, lambda: HTMLResponse(PAGES[path], headers={"Cache-Control": "no-cache"}), methods=["GET", "HEAD"])


def add_file(name, kind):
    app.add_api_route("/" + name, lambda: FileResponse(ROOT / "site" / name, media_type=kind, headers={"Cache-Control": "public, max-age=86400"}), methods=["GET", "HEAD"])


for _path in PAGES:
    add_page(_path)
for _name, _kind in FILES.items():
    add_file(_name, _kind)


@app.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nSitemap: {ADDRESS}/sitemap.xml\n", media_type="text/plain")


@app.get("/sitemap.xml")
def sitemap():
    urls = "".join(f"<url><loc>{ADDRESS}{p}</loc></url>" for p in [*PAGES, "/studio"])
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', media_type="application/xml")


@app.middleware("http")
async def safe_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "strict-origin-when-cross-origin"})
    return response


@app.exception_handler(AnyHTTPException)
async def http_error(request: Request, e):
    if e.status_code == 404 and "text/html" in request.headers.get("accept", ""):
        return HTMLResponse(NOT_FOUND, 404)
    return JSONResponse({"error": e.detail}, e.status_code)


# ------------------------------------------------------------------ the speech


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
    try:
        return await say(text, with_backups(names), rate, pitch, volume)
    except Exception as e:
        print("voice service:", type(e).__name__, names)
        raise explain(e)


@app.get("/studio")
def studio():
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
    return await sample(request, character_id, next(x for x in BY_ID[character_id]["languages"] if x in LANGUAGES))


@app.get("/hello/{language}")
async def hello(request: Request, language: str):
    if language not in LANGUAGES:
        raise HTTPException(404, "That language is not available.")
    return await sample(request, next((c for c in CHARACTERS if language in c["languages"]), CHARACTERS[0])["id"], language)


async def sample(request, character_id, language):
    check_visitor(request)
    v = voice_for(character_id, language)
    _, data = await first_working(SAMPLES[language], candidates(v["voice"], language), v["rate"], v["pitch"], 0)
    return Response(data, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400, s-maxage=2592000"})


if __name__ == "__main__":
    import threading
    import webbrowser

    import uvicorn

    threading.Timer(1.5, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
