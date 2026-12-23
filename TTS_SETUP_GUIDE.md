# TTS/XTTS v2 Installation Guide

## Overview

Your project now has **two TTS options**:

### Option 1: edge-tts (Current Python 3.13)
- ✓ Works on Python 3.13+
- ✓ High-quality Microsoft Azure voices
- ✓ Already installed and ready
- ✓ 50+ languages supported
- ✗ Requires internet connection
- **Status: Ready to use immediately**

### Option 2: XTTS v2 (Requires Python 3.10)
- ✓ High-quality voice synthesis
- ✓ Multilingual support (17+ languages)
- ✓ Voice cloning capabilities
- ✓ Works offline
- ✗ Requires separate Python 3.10 environment
- ✗ Larger model (~2GB)
- **Status: Setup required**

---

## Quick Start

### Using edge-tts (Current Python 3.13)

**Status: Already installed and ready!**

Edge-tts is already in your requirements and automatically used by your FastAPI application.

Your app uses high-quality Microsoft/Azure voices:
- English: AriaNeural, GuyNeural, etc.
- Spanish, French, German, Italian, Portuguese, Russian
- Chinese, Japanese, Korean, Arabic, Hindi, Thai, Turkish
- And 30+ more languages

No additional setup needed - your main.py is ready to use edge-tts!

---

### Setting Up XTTS v2 (Python 3.10)

#### Prerequisites
- Python 3.10 must be installed (or available from Microsoft Store)

#### Installation Steps

1. **Run the setup script**:
```powershell
.\setup_xtts_py310.ps1
```

The script will:
- Create a virtual environment at `venv_xtts/`
- Install PyTorch and TTS library
- Download the XTTS v2 model (~2GB)

2. **Verify installation**:
```powershell
.\venv_xtts\Scripts\Activate.ps1
python -c "from TTS.api import TTS; print('✓ XTTS installed')"
deactivate
```

---

## Using XTTS v2

After activation:

```python
# In venv_xtts environment
from TTS.api import TTS

# Initialize model
tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2", gpu=True)

# Generate speech
tts.tts_to_file(
    text="Hello world",
    speaker_wav=None,  # or path to reference voice
    language="en",
    file_path="output.wav"
)
```

---

## Available Models

XTTS v2 supports multiple languages:
- **English**: en
- **Spanish**: es
- **French**: fr
- **German**: de
- **Italian**: it
- **Portuguese**: pt
- **Polish**: pl
- **Turkish**: tr
- **Russian**: ru
- **Dutch**: nl
- **Czech**: cs
- **Arabic**: ar
- **Chinese**: zh, zh-cn
- **Japanese**: ja
- **Hindi**: hi
- **Finnish**: fi
- **Korean**: ko
- **Swedish**: sv

---

## Testing Both Engines

Run the comprehensive test:

```powershell
python test_tts_both.py
```

This tests:
- ✓ pyttsx3 functionality (current environment)
- ✓ XTTS v2 functionality (if venv_xtts exists)

---

## Integration with FastAPI

Your `main.py` already detects available TTS engines:

```python
PYTTSX3_AVAILABLE  # True if pyttsx3 installed
TTS_AVAILABLE      # True if Coqui TTS available
XTTS_AVAILABLE     # True if XTTS v2 available
```

---

## Troubleshooting

### "Python 3.10 not found"
- Install from: https://www.python.org/downloads/release/python-3100/
- Or from Microsoft Store (recommended for Windows)

### XTTS model download fails
- Check internet connection
- Models cache location: `%APPDATA%\TTS_HOME\` or your project folder
- Re-run the setup script to retry

### Memory issues
- XTTS v2 requires ~4-6GB RAM
- Use `gpu=False` for CPU inference (much slower)

### pyttsx3 not producing audio
- Verify Windows audio is working
- Try different voices: `tts.set_voice(1)` or `tts.set_voice(0)`

---

## Files Reference

| File | Purpose |
|------|---------|
| `requirements.txt` | Updated with TTS packages |
| `pyttsx3_tts.py` | Wrapper class for pyttsx3 |
| `setup_xtts_py310.ps1` | Python 3.10 venv setup script |
| `test_tts_both.py` | Test both TTS engines |
| `main.py` | Updated with pyttsx3 support |

---

## Next Steps

1. ✓ **Test pyttsx3**: `python pyttsx3_tts.py`
2. ⏳ **Setup XTTS v2** (optional): `.\setup_xtts_py310.ps1`
3. 🧪 **Test both**: `python test_tts_both.py`
4. 🚀 **Integrate**: Modify your endpoints to use your preferred engine

---

## Performance Comparison

| Feature | edge-tts | pyttsx3 | XTTS v2 |
|---------|----------|---------|---------|
| Quality | ★★★★★ | ★★☆☆☆ | ★★★★★ |
| Speed | ★★★★☆ | ★★★★★ | ★★☆☆☆ |
| Offline | ✗ | ✓ | ✓ |
| Languages | 50+ | 1-2 | 17+ |
| GPU Required | ✗ | ✗ | ✓ (fast) |
| Python 3.13 | ✓ | ✓ | ✗ |

