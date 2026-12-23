"""Turns text into MP3 data with Microsoft's online voices. Shared by the desktop app and the web version."""
import asyncio
import re

import edge_tts
from fastapi import HTTPException

from voices import backup_voices

NoAudio = edge_tts.exceptions.NoAudioReceived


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


def candidates(voice, language):
    return [voice, *backup_voices(voice, language)]


async def _once(text, voice, settings):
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
    except asyncio.TimeoutError:
        if data:
            raise
    finally:
        await stream.aclose()
    if not data:
        raise NoAudio("empty")
    return bytes(data)


async def speak_part(text, voice, rate, pitch, volume, tries):
    settings = {"rate": f"{rate:+d}%", "pitch": f"{pitch:+d}Hz", "volume": f"{volume:+d}%"}
    for attempt in range(tries):
        try:
            return await asyncio.wait_for(_once(text, voice, settings), 150)
        except Exception as e:  # network faults come in many types
            error = e
            if attempt + 1 < tries:
                await asyncio.sleep(attempt + 1)
    raise error


def explain(error):
    if isinstance(error, NoAudio):
        return HTTPException(502, "No speech came back. Check that the text is in the language you chose, then try again.")
    return HTTPException(502, f"The voice service could not be reached. Try again in a moment. ({type(error).__name__})")
