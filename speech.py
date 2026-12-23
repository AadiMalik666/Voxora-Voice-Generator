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


SLOW = 6  # seconds without sound before a second try starts alongside the first


async def _once(text, voice, settings, started):
    data = bytearray()
    stream = edge_tts.Communicate(text, voice, **settings).stream()
    try:
        while True:
            # Some voices need up to 15 seconds to begin. After that the service closes the connection itself.
            chunk = await asyncio.wait_for(anext(stream), 15 if data else 20)
            if chunk["type"] == "audio":
                data += chunk["data"]
                started.set()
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


async def speak(text, plan, rate, pitch, volume):
    """Tries the voices in `plan` in order and returns (voice, MP3 data) of the first that finishes.

    The next one starts when an earlier one failed, or has been silent for a while."""
    settings = {"rate": f"{rate:+d}%", "pitch": f"{pitch:+d}Hz", "volume": f"{volume:+d}%"}
    plan, started, running, error = list(plan), asyncio.Event(), {}, None
    try:
        while running or plan:
            if plan and not started.is_set():
                voice = plan.pop(0)
                running[asyncio.create_task(_once(text, voice, settings, started))] = voice
            done, _ = await asyncio.wait(running, timeout=SLOW if plan and not started.is_set() else None, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                voice = running.pop(task)
                if not task.exception():
                    return voice, task.result()
                error = task.exception()
                started.clear()
                if plan and not running:
                    await asyncio.sleep(1)
        raise error
    finally:
        for task in running:
            task.cancel()
        await asyncio.gather(*running, return_exceptions=True)


def with_backups(names):
    """The usual voice gets two tries before its backups, and a last one after them."""
    return [names[0], *names, names[0]] if len(names) > 1 else names * 4


def explain(error):
    if isinstance(error, NoAudio):
        return HTTPException(502, "No speech came back. Check that the text is in the language you chose, then try again.")
    return HTTPException(502, f"The voice service could not be reached. Try again in a moment. ({type(error).__name__})")
