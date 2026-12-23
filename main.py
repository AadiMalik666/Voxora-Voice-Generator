"""The part of Voxora that makes the speech. desktop.py opens it in its own window (run.bat starts that).

python main.py  opens the same app in the web browser instead."""
import asyncio
import json
import os
import re
import tempfile
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Optional

import edge_tts
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

import elevenlabs_service as eleven
from voices import BY_ID, CHARACTERS, LANGUAGES, SAMPLES, backup_voices, voice_for

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("VOICE_DATA_DIR", ROOT))
OUTPUT = DATA / "outputs"
OUTPUT.mkdir(parents=True, exist_ok=True)
HISTORY = OUTPUT / "history.json"
KEY_FILE = DATA / ".env"
MAX_TEXT = 100_000
MAX_UPLOAD = 200 * 1024 * 1024
clones = eleven.Clones(DATA / "models" / "clones.json")
lock = threading.Lock()
progress = {}  # job id from the page -> parts done and parts in total

app = FastAPI(title="Voxora")


@app.middleware("http")
async def own_page_only(request: Request, call_next):
    """Other websites open in the browser must not be able to use this server."""
    host = request.headers.get("host", "")
    origin = request.headers.get("origin")
    if host.split(":")[0] not in ("127.0.0.1", "localhost") or (origin and origin != f"http://{host}"):
        return JSONResponse({"error": "Forbidden"}, 403)
    return await call_next(request)


@app.exception_handler(HTTPException)
async def http_error(_, e):
    return JSONResponse({"error": e.detail}, e.status_code)


def api_key():
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    if KEY_FILE.exists():
        m = re.search(r"^ELEVENLABS_API_KEY=(\S+)", KEY_FILE.read_text("utf-8"), re.M)
        return m and m[1]
    return None


def need_key():
    key = api_key()
    if not key:
        raise HTTPException(400, "Add your ElevenLabs API key first.")
    return key


def read_history():
    try:
        return json.loads(HISTORY.read_text("utf-8"))
    except (OSError, ValueError):
        return []


def write_history(items):
    tmp = HISTORY.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1), "utf-8")
    tmp.replace(HISTORY)


# ---------------------------------------------------------------- information
@app.get("/")
def page():
    return FileResponse(ROOT / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/status")
def status():
    return {"characters": len(CHARACTERS), "languages": len(LANGUAGES), "cloning_ready": bool(api_key()), "max_text": MAX_TEXT}


@app.get("/characters")
def characters():
    return {"total": len(CHARACTERS), "characters": [{**c, "languages": [x for x in c["languages"] if x in LANGUAGES]} for c in CHARACTERS]}


@app.get("/languages")
def languages():
    return {"total": len(LANGUAGES), "languages": [{"code": c, "name": n} for c, n in LANGUAGES.items()]}


# ----------------------------------------------------------------- generating
def split_text(text, size=900):
    """Cuts long text at sentence ends, or at spaces, so that the parts can be made at the same time."""
    parts = []
    while len(text) > size:
        window = text[:size]
        ends = [x.end() for x in re.finditer(r"[.!?\u2026\u061f\u06d4\u0964]+[\"')\u201d\u00bb]*\s|[\u3002\uff01\uff1f]|\n", window)]
        cut = ends[-1] if ends and ends[-1] > size // 3 else window.rfind(" ") + 1 or size
        parts.append(text[:cut])
        text = text[cut:]
    parts.append(text)
    return [p for p in parts if re.search(r"\w", p)]


async def edge_part(text, voice, settings):
    data = bytearray()
    stream = edge_tts.Communicate(text, voice, **settings).stream()
    try:
        while True:
            # A refused voice stays silent for about 14 seconds. Working ones start within a few, so do not wait that long.
            chunk = await asyncio.wait_for(anext(stream), 60 if data else 8)
            if chunk["type"] == "audio":
                data += chunk["data"]
    except StopAsyncIteration:
        pass
    except TimeoutError:
        if data:
            raise
    finally:
        await stream.aclose()
    if not data:
        raise edge_tts.exceptions.NoAudioReceived("empty")
    return bytes(data)


async def edge_speak(text, target, language, voice, rate, pitch, volume, job):
    """Writes the MP3 and returns the voice that was really used."""
    settings = {"rate": f"{rate:+d}%", "pitch": f"{pitch:+d}Hz", "volume": f"{volume:+d}%"}
    parts = split_text(text)
    limit = asyncio.Semaphore(4)
    last = None

    async def make(part, name, tries):
        for attempt in range(tries):
            try:
                async with limit:
                    data = await asyncio.wait_for(edge_part(part, name, settings), 150)
                if job in progress:
                    progress[job]["done"] += 1
                return data
            except Exception as e:  # network faults come in many types
                error = e
                await asyncio.sleep(attempt + 1)
        raise error

    for name in [voice, *backup_voices(voice, language)]:
        progress[job] = {"done": 0, "total": len(parts)}
        tasks = []
        try:
            first = await make(parts[0], name, 2)  # finds out whether this voice works before starting the rest
            tasks = [asyncio.create_task(make(p, name, 4)) for p in parts[1:]]
            target.write_bytes(b"".join([first, *await asyncio.gather(*tasks)]))
            return name
        except Exception as e:
            last = e
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if not isinstance(e, edge_tts.exceptions.NoAudioReceived):
                break
    if isinstance(last, edge_tts.exceptions.NoAudioReceived):
        raise HTTPException(502, "No speech came back. Check that the text is in the language you chose and that the internet works, then try again.")
    raise HTTPException(502, f"The voice service could not be reached. Check your internet connection. ({type(last).__name__})")


@app.get("/progress/{job}")
def get_progress(job: str):
    return progress.get(job, {"done": 0, "total": 0})


@app.post("/generate")
async def generate(
    text: str = Form(""), language: str = Form("en"), character_id: Optional[int] = Form(None), clone: Optional[str] = Form(None),
    rate: int = Form(0, ge=-50, le=100), pitch: int = Form(0, ge=-50, le=50), volume: int = Form(0, ge=-50, le=50), job: str = Form("", max_length=60),
):
    text = text.strip()
    if not re.search(r"\w", text):
        raise HTTPException(400, "Type some text first.")
    if len(text) > MAX_TEXT:
        raise HTTPException(400, f"The text is too long. The limit is {MAX_TEXT:,} characters.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if clone:
        item = clones.all().get(clone)
        if not item:
            raise HTTPException(404, "That cloned voice does not exist.")
        name, label = item["name"], "Cloned voice"
    else:
        if character_id not in BY_ID:
            raise HTTPException(400, "Choose a character.")
        if language not in LANGUAGES:
            raise HTTPException(400, "That language is not available.")
        name, label = BY_ID[character_id]["name"], LANGUAGES[language]
    note = ""
    file = OUTPUT / f"{re.sub(r'[^A-Za-z0-9-]+', '_', name)}_{'clone' if clone else language}_{stamp}.mp3"
    try:
        if clone:
            await eleven.speak(need_key(), clone, text, file)
        else:
            v = voice_for(character_id, language)
            used = await edge_speak(text, file, language, v["voice"], v["rate"] + rate, v["pitch"] + pitch, volume, job)
            if used != v["voice"]:
                note = f"{name}'s usual {label} voice did not respond, so another {label} voice was used."
    except eleven.ServiceError as e:
        file.unlink(missing_ok=True)
        raise HTTPException(502, str(e))
    except HTTPException:
        file.unlink(missing_ok=True)
        raise
    finally:
        progress.pop(job, None)
    entry = {"file": file.name, "name": name, "language": label, "text": text[:140], "bytes": file.stat().st_size, "at": datetime.now().isoformat(timespec="seconds")}
    with lock:
        write_history([entry, *read_history()])
    return {**entry, "note": note}


@app.get("/preview/{character_id}")
async def preview(character_id: int):
    """A short sample in the character's own language, made once and then kept."""
    if character_id not in BY_ID:
        raise HTTPException(404, "That character does not exist.")
    file = OUTPUT / "previews" / f"{character_id}.mp3"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        language = next(x for x in BY_ID[character_id]["languages"] if x in LANGUAGES)
        v = voice_for(character_id, language)
        try:
            await edge_speak(SAMPLES[language], file, language, v["voice"], v["rate"], v["pitch"], 0, f"preview-{character_id}")
        finally:
            progress.pop(f"preview-{character_id}", None)
    return FileResponse(file, media_type="audio/mpeg")


# -------------------------------------------------------------------- history
@app.get("/history")
def history():
    return {"items": [i for i in read_history() if (OUTPUT / i["file"]).exists()]}


def recorded(name):
    if not any(i["file"] == name for i in read_history()):  # only files this app made, never a path
        raise HTTPException(404, "File not found.")
    return OUTPUT / name


@app.get("/audio/{name}")
def audio(name: str, download: bool = False):
    path = recorded(name)
    if not path.exists():
        raise HTTPException(404, "File not found.")
    return FileResponse(path, media_type="audio/mpeg", filename=name if download else None)


@app.delete("/audio/{name}")
def delete_audio(name: str):
    path = recorded(name)
    path.unlink(missing_ok=True)
    with lock:
        write_history([i for i in read_history() if i["file"] != name])
    return {"ok": True}


# -------------------------------------------------------------------- cloning
@app.post("/key")
async def save_key(key: str = Form(...)):
    key = key.strip()
    if not re.fullmatch(r"\w{16,200}", key):
        raise HTTPException(400, "That does not look like an ElevenLabs API key.")
    try:
        await eleven.check_key(key)
    except eleven.ServiceError as e:
        raise HTTPException(400, str(e))
    KEY_FILE.write_text(f"ELEVENLABS_API_KEY={key}\n", "utf-8")
    return {"ok": True}


@app.get("/clones")
def list_clones():
    return {"items": [{"id": i, **c} for i, c in clones.all().items()]}


@app.post("/clones")
async def create_clone(name: str = Form(..., min_length=1, max_length=60), consent: bool = Form(False), sample: UploadFile = File(...)):
    if not consent:
        raise HTTPException(400, "Confirm that this is your own voice, or that the speaker has given you permission.")
    key = need_key()
    with tempfile.TemporaryDirectory() as tmp:
        source, size = Path(tmp) / "upload", 0  # the uploaded file name is never used as a path
        with source.open("wb") as f:
            while chunk := await sample.read(1 << 20):
                size += len(chunk)
                if size > MAX_UPLOAD:
                    raise HTTPException(413, "The recording is too large. One or two minutes is enough.")
                f.write(chunk)
        try:
            voice_id = await eleven.create_voice(key, name.strip(), source)
        except eleven.ServiceError as e:
            raise HTTPException(502, str(e))
    with lock:
        clones.save({**clones.all(), voice_id: {"name": name.strip(), "created": datetime.now().isoformat(timespec="seconds")}})
    return {"id": voice_id, "name": name.strip()}


@app.delete("/clones/{voice_id}")
async def remove_clone(voice_id: str):
    if voice_id not in clones.all():
        raise HTTPException(404, "That cloned voice does not exist.")
    try:
        await eleven.delete_voice(need_key(), voice_id)
    except eleven.ServiceError as e:
        raise HTTPException(502, str(e))
    with lock:
        clones.save({i: c for i, c in clones.all().items() if i != voice_id})
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    threading.Timer(1.5, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
