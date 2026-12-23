"""Real voice cloning through the ElevenLabs API. Needs the user's own API key; cloning needs a paid ElevenLabs plan."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

import httpx
import imageio_ffmpeg

API = os.environ.get("ELEVENLABS_API", "https://api.elevenlabs.io/v1")
SAMPLE_SECONDS = 120  # one to two clean minutes is what ElevenLabs recommends for an instant clone


class ServiceError(Exception):
    pass


async def _request(key, method, path, **kw):
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            r = await client.request(method, API + path, headers={"xi-api-key": key}, **kw)
    except httpx.HTTPError as e:
        raise ServiceError("Could not reach ElevenLabs. Check your internet connection.") from e
    if r.is_success:
        return r
    try:
        detail = r.json().get("detail")
        said = detail.get("message") if isinstance(detail, dict) else str(detail)
    except (ValueError, AttributeError):
        said = f"HTTP {r.status_code}"
    raise ServiceError(f"ElevenLabs said: {said}")


async def check_key(key):
    await _request(key, "GET", "/voices")


def prepare_sample(source: Path, target: Path):
    """Turns any audio or video file into a short mono MP3 that is small enough to upload."""
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", str(source), "-vn", "-t", str(SAMPLE_SECONDS),
                        "-ac", "1", "-ar", "44100", "-b:a", "128k", str(target)], capture_output=True, text=True, errors="replace")
    if r.returncode or not target.exists() or target.stat().st_size < 2000:
        raise ServiceError("That file has no usable sound. Upload a clear recording of one person speaking.")


async def create_voice(key, name, sample: Path):
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / "sample.mp3"
        prepare_sample(sample, mp3)
        r = await _request(key, "POST", "/voices/add", data={"name": name}, files={"files": ("sample.mp3", mp3.read_bytes(), "audio/mpeg")})
    return r.json()["voice_id"]


async def speak(key, voice_id, text, target: Path):
    r = await _request(key, "POST", f"/text-to-speech/{voice_id}", json={"text": text, "model_id": "eleven_multilingual_v2"})
    target.write_bytes(r.content)


async def delete_voice(key, voice_id):
    await _request(key, "DELETE", f"/voices/{voice_id}")


class Clones:
    def __init__(self, path: Path):
        self.path = path

    def all(self):
        return json.loads(self.path.read_text("utf-8")) if self.path.exists() else {}

    def save(self, clones):
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(clones, indent=2), "utf-8")
