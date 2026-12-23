# ElevenLabs Voice Cloning Setup Guide

## Step 1: Get ElevenLabs API Key

1. Visit **https://elevenlabs.io** (free account available)
2. Sign up or log in
3. Navigate to **Account → API Key**
4. Copy your API key (keep it secret!)

Example API key format: `sk_...` (long string of characters)

## Step 2: Set Environment Variable (Windows)

You have TWO OPTIONS:

### Option A: Set Permanently (Recommended)
```powershell
# Run PowerShell as Administrator
[Environment]::SetEnvironmentVariable("ELEVENLABS_API_KEY", "your_api_key_here", [EnvironmentVariableTarget]::User)
```

Then restart your terminal/IDE for the change to take effect.

### Option B: Set for Current Session Only
```powershell
$env:ELEVENLABS_API_KEY = "your_api_key_here"
# Then run your API server in the same PowerShell window
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Option C: Create a .env File (Alternative)
1. Create a file named `.env` in your project directory
2. Add this line:
   ```
   ELEVENLABS_API_KEY=your_api_key_here
   ```
3. Install python-dotenv: `pip install python-dotenv`
4. The main.py will automatically load it

## Step 3: Verify Setup

Run this to test:
```powershell
python elevenlabs_service.py
```

Or run the API server:
```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

You should see:
```
✓ ElevenLabs voice cloning enabled
✓ Loaded N cached ElevenLabs voices
```

## Step 4: Use in Web App

1. Go to **http://localhost:8080**
2. Select your trained model (e.g., "witches")
3. Enter text to generate
4. Click "Generate Voice"
5. The system will:
   - Clone your voice from training samples (first time, takes 5-10 seconds)
   - Cache the cloned voice for future use
   - Generate speech using your cloned voice

## How It Works

**First Generation (with new model):**
1. ✅ Reads training sample audio from `models/training_samples/{model_name}/`
2. ✅ Uploads sample to ElevenLabs API
3. ✅ ElevenLabs creates a cloned voice
4. ✅ Stores voice_id in cache: `models/elevenlabs_voices.json`
5. ✅ Generates speech using your cloned voice
6. ✅ Returns audio file

**Subsequent Generations:**
1. ✅ Uses cached voice_id from `elevenlabs_voices.json`
2. ✅ Generates speech instantly (no re-cloning)
3. ✅ All outputs sound like your training speaker

## Pricing

- **Free Tier**: 10,000 characters/month
- **Pro Tier**: Starting at $5-15/month for unlimited

Visit https://elevenlabs.io/pricing for current rates.

## Features Supported

- **Voice Cloning**: Clone from your training samples
- **Multilingual**: Works with multiple languages
- **Voice Settings**:
  - Stability: Controls voice consistency (0.0-1.0, default 0.5)
  - Similarity Boost: How closely it matches the sample (0.0-1.0, default 0.75)
  - Style: Voice tone variation (0-1)

## Troubleshooting

**Error: "ELEVENLABS_API_KEY not set"**
- Set the environment variable as shown in Step 2
- Restart your terminal/IDE
- Verify with: `echo $env:ELEVENLABS_API_KEY` (PowerShell)

**Error: "Voice cloning failed"**
- Check API key is valid and has remaining quota
- Ensure training samples exist in `models/training_samples/{model_name}/`
- Check internet connection
- Try manually at https://elevenlabs.io/voice-lab

**Slow Generation**
- First generation clones the voice (5-10 seconds)
- Subsequent generations use cache (1-3 seconds)
- Check your internet speed

**Audio Quality Issues**
- Ensure training samples are clear and high-quality
- Use at least 1 training sample (5+ recommended)
- Try adjusting similarity_boost in elevenlabs_service.py

## Next Steps

✅ Set ELEVENLABS_API_KEY environment variable
✅ Restart the API server
✅ Generate a voice with your trained model
✅ Compare output to your original training videos

Your witches model will now sound like the witch speaker from your YouTube videos!
