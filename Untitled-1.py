# =========================
# FULL AI VOICE GENERATOR PROJECT
# Supports:
# - XTTS v2 (fast + good quality)
# - Tortoise TTS (very high quality)
# - Long text handling
# - Voice cloning (via sample)
# =========================

# ---------- INSTALL REQUIREMENTS ----------
# pip install TTS tortoise-tts fastapi uvicorn pydub python-multipart

# ---------- BACKEND: main.py ----------

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse
import os
from pydub import AudioSegment

app = FastAPI()

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------- LOAD MODELS ----------
print("Loading XTTS...")
from TTS.api import TTS
xtts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")

print("Loading Tortoise...")
from tortoise.api import TextToSpeech
from tortoise.utils.audio import load_voice

tortoise = TextToSpeech()

# ---------- TEXT SPLITTING ----------
def split_text(text, max_length=300):
    sentences = text.split(".")
    chunks = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) < max_length:
            current += sentence + "."
        else:
            chunks.append(current)
            current = sentence + "."

    chunks.append(current)
    return chunks

# ---------- XTTS GENERATION ----------
def generate_xtts(text, speaker_path):
    chunks = split_text(text)
    files = []

    for i, chunk in enumerate(chunks):
        file_path = f"{OUTPUT_DIR}/xtts_{i}.wav"
        xtts.tts_to_file(
            text=chunk,
            speaker_wav=speaker_path,
            language="en",
            file_path=file_path
        )
        files.append(file_path)

    return merge_audio(files, "xtts_final.mp3")

# ---------- TORTOISE GENERATION ----------
def generate_tortoise(text, speaker_path):
    voice_samples, conditioning_latents = load_voice(speaker_path)

    chunks = split_text(text)
    files = []

    for i, chunk in enumerate(chunks):
        gen = tortoise.tts_with_preset(chunk, voice_samples=voice_samples, conditioning_latents=conditioning_latents)
        file_path = f"{OUTPUT_DIR}/tortoise_{i}.wav"
        gen.save(file_path)
        files.append(file_path)

    return merge_audio(files, "tortoise_final.mp3")

# ---------- MERGE AUDIO ----------
def merge_audio(files, output_name):
    combined = AudioSegment.empty()

    for f in files:
        sound = AudioSegment.from_wav(f)
        combined += sound

    final_path = f"{OUTPUT_DIR}/{output_name}"
    combined.export(final_path, format="mp3")

    return final_path

# ---------- API ENDPOINT ----------
@app.post("/generate")
async def generate(
    text: str = Form(...),
    model: str = Form(...),
    voice: UploadFile = File(...)
):
    voice_path = f"{OUTPUT_DIR}/{voice.filename}"

    with open(voice_path, "wb") as f:
        f.write(await voice.read())

    if model == "xtts":
        output = generate_xtts(text, voice_path)
    else:
        output = generate_tortoise(text, voice_path)

    return FileResponse(output, media_type="audio/mpeg", filename="output.mp3")


# ---------- RUN SERVER ----------
# uvicorn main:app --reload


# =========================
# FRONTEND (React - App.js)
# =========================

"""
import React, { useState } from 'react';

function App() {
  const [text, setText] = useState('');
  const [model, setModel] = useState('xtts');
  const [voice, setVoice] = useState(null);

  const handleSubmit = async () => {
    const formData = new FormData();
    formData.append('text', text);
    formData.append('model', model);
    formData.append('voice', voice);

    const res = await fetch('http://127.0.0.1:8000/generate', {
      method: 'POST',
      body: formData
    });

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = 'voice.mp3';
    a.click();
  };

  return (
    <div style={{ padding: 40 }}>
      <h1>AI Voice Generator</h1>

      <textarea
        rows={10}
        cols={50}
        placeholder="Enter long text..."
        onChange={(e) => setText(e.target.value)}
      />

      <br /><br />

      <select onChange={(e) => setModel(e.target.value)}>
        <option value="xtts">XTTS (Fast)</option>
        <option value="tortoise">Tortoise (High Quality)</option>
      </select>

      <br /><br />

      <input type="file" onChange={(e) => setVoice(e.target.files[0])} />

      <br /><br />

      <button onClick={handleSubmit}>Generate Voice</button>
    </div>
  );
}

export default App;
"""

# =========================
# PROJECT STRUCTURE
# =========================
# project/
# ├── main.py
# ├── outputs/
# ├── frontend/
# │   └── App.js
#
# =========================
# NOTES
# =========================
# - XTTS = fast + good
# - Tortoise = slow + ultra realistic
# - Use GPU for best performance
# - Long text handled via chunking
# =========================