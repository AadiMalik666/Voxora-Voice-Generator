# Voxora

A desktop app that turns text into speech with 101 characters in 32 languages, and saves each result as an MP3.

## Start

Double-click **Voxora** (or `run.bat`) in this folder. On a new computer use `run.bat` first: it installs what the app needs into `.venv`.
You need Windows 10 or 11, Python 3.10 or newer, and an internet connection.

## What it does

- **Create speech:** type text, choose a voice, and set the speed, pitch and volume. Up to 100,000 characters; long text is split and joined again automatically.
- **Listen first:** every voice has a play button with a short sample in its own language.
- **Recordings:** play, save or delete what you made. The files are in `outputs/`.
- **Clone a voice:** uses ElevenLabs, a separate paid service. It needs your own API key and a plan with instant voice cloning. Clone only your own voice, or one you have permission to use.

## Web version

`main.py` is a full website: a home page where visitors can try a voice, a gallery of all voices, a guide, about and privacy pages, and the studio (the same tool as the desktop app). The pages are in `site/`. Double-click `run_web.bat` to try it on this computer.
To put it online, import this repository in Vercel; no settings are needed. Nothing is stored on the server: each visitor's recordings stay in their own browser. Voice cloning is only in the desktop app. Texts can have up to 20,000 characters.

The voices come from Microsoft's online service through `edge-tts`, which is not an official interface. It may refuse requests from hosting companies.

The 101 characters share Microsoft's neural voices. Characters who share a voice in one of their own languages get a different pitch or speed.
Armenian is not offered, because the service has no Armenian voice.

## Files

| File | Purpose |
|---|---|
| `desktop.py` | Opens the app window |
| `local_app.py` | The server inside the desktop app |
| `main.py` | The web version |
| `speech.py` | Makes the speech, for both |
| `voices.py`, `voices.json` | Which real voice each character uses |
| `characters.json` | The characters |
| `elevenlabs_service.py` | Voice cloning |
| `index.html` | The design of the window |
| `tests/` | Tests: `.venv\Scripts\python -m unittest discover tests` |
| `backup_2026-12-23/` | The files as they were before the rebuild |

`.env` holds your ElevenLabs key. Never share or upload it.

The other guides (`QUICKSTART.md`, `COMPLETION_REPORT.md` and so on), the `test_*.py` files next to this one, `train_model.py`, `voice_cloner.py` and `tts_service.py` belong to the old version and are no longer used.

## Team
Built by Abdul Ahad Razaq.
