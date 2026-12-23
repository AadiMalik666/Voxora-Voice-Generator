# 🎓 AI Voice Generator - Model Training Guide

## ✨ New Features Added

### 1. **Model Training System** (`train_model.py`)
- Train custom voice models from your own voice samples
- Supports XTTS v2 (advanced voice cloning) and Glow-TTS (fast, lightweight)
- Easily manage trained models through the web interface

### 2. **New Backend Endpoints** (in `main.py`)
- `GET /models` - List all trained models
- `GET /models/{model_name}` - Get details about a specific model
- `POST /train` - Start model training
- `POST /upload-training-sample` - Upload voice samples for training
- `DELETE /models/{model_name}` - Delete a trained model

### 3. **Enhanced Web Interface** (in `index.html`)
- **Tab System**: Switch between "Generate Voice" and "Train Model"
- **Server Status Indicator**: Shows if backend is running
- **Better Error Handling**: Automatic fallback to alternate server ports
- **Trained Models Display**: View and manage your trained models
- **Training Sample Upload**: Batch upload WAV files for training
- **Progress Tracking**: Real-time upload progress display

### 4. **Fixed Fetch Error**
- ❌ **Before**: "Error: Failed to fetch" with no fallback options
- ✅ **After**: 
  - Tries primary server (127.0.0.1:8000)
  - Falls back to localhost:8000 and 127.0.0.1:8080
  - Shows clear server status (✅ Connected / ❌ Offline)
  - Better error messages

---

## 🚀 How to Use

### Training a Custom Voice Model

#### Step 1: Prepare Voice Samples
1. Record 5-10 WAV files of yourself speaking clearly
2. Each sample should be 10-30 seconds long
3. Save as `.wav` format
4. Good audio quality (minimize background noise)

#### Step 2: Upload Through Web Interface
1. Click the **"🎓 Train Model"** tab
2. Enter a **Model Name** (e.g., "my_voice")
3. Enter **Speaker Name** (e.g., "Alex")
4. Select **Model Type**:
   - **XTTS v2** (Recommended): Advanced voice cloning, supports multiple languages
   - **Glow-TTS**: Faster, lighter weight, English only
5. Click "Upload Voice Samples" and select all your WAV files
6. Click **"Start Training"**
7. Wait for training to complete (5-30 minutes depending on files and model type)

#### Step 3: Use Your Trained Model
1. Go to **"🎙️ Generate Voice"** tab
2. The trained model will be available when you train custom voices
3. Use it just like any other character/model

### Training via Command Line

```bash
# Train XTTS model
python train_model.py train_xtts my_model john_voice voice_samples/

# Train Glow-TTS model
python train_model.py train_glow my_model john_voice training_data/

# List trained models
python train_model.py list_models

# Get model info
python train_model.py get_model my_model

# Delete a model
python train_model.py delete_model my_model
```

---

## 📋 File Structure

```
.
├── train_model.py              # ✨ NEW: Model training script
├── main.py                     # Updated: Added training endpoints
├── index.html                  # Updated: Added training UI + error handling
├── characters.json             # Character data
├── requirements.txt            # Python dependencies
├── outputs/                    # Generated audio files
└── models/                     # ✨ NEW: Trained models directory
    ├── models_manifest.json    # Trained models registry
    └── training_samples/       # Uploaded training samples
        └── {model_name}/       # Per-model training files
```

---

## ⚙️ Installation

### For Basic Usage (No Training)
```bash
pip install -r requirements.txt
python main.py
```

### For Model Training (Requires Python <3.13)
```bash
pip install -r requirements-full.txt
python main.py
```

---

## 🐛 Troubleshooting

### Error: "Server Offline"
- Check if backend is running: `python main.py`
- Try alternative ports: localhost:8000 or 127.0.0.1:8080
- Check firewall settings

### Error: "TTS not available"
- Python 3.13+ doesn't support TTS library
- Use Python 3.11 or 3.12
- Install full requirements: `pip install -r requirements-full.txt`

### Training Fails
- Ensure WAV files are valid format
- Check available disk space (models can be 1-5GB)
- Verify sufficient RAM (4GB minimum)
- Try Glow-TTS if XTTS fails

### Upload Stuck
- Check file sizes (larger files may take longer)
- Verify internet connection
- Try uploading fewer files at once

---

## 📊 API Examples

### List Trained Models
```bash
curl http://127.0.0.1:8000/models
```

### Upload Training Sample
```bash
curl -X POST http://127.0.0.1:8000/upload-training-sample \
  -F "model_name=my_voice" \
  -F "file=@sample1.wav"
```

### Start Training
```bash
curl -X POST http://127.0.0.1:8000/train \
  -d "model_name=my_voice&speaker_name=John&model_type=xtts"
```

---

## 🎯 Key Improvements

✅ **Fixed "Error: Failed to fetch"**
- Automatic server fallback
- Better error messages  
- Real-time status indicator

✅ **Added Model Training**
- Train custom voice models
- XTTS v2 voice cloning support
- Manage trained models

✅ **Improved UI/UX**
- Tab-based interface
- Server status display
- Model management panel
- Better error handling

---

## 📝 Notes

- Training takes 5-30 minutes depending on sample count and model type
- Trained models are saved in `models/` directory
- Original characters (100+) still available without training
- Voice upload remains optional for voice generation
- All models are local - no data sent to external servers

---

## 🔗 Resources

- [XTTS v2 Documentation](https://docs.coqui.ai/en/latest/models/xtts.html)
- [TTS Library GitHub](https://github.com/coqui-ai/TTS)
- [FastAPI Docs](https://fastapi.tiangolo.com/)

---

Enjoy your custom voice models! 🎉
