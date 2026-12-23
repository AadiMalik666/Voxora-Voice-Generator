"""
AI Voice Model Training Script
Trains custom TTS models for voice cloning
Supports multiple audio and video formats
"""

import os
import json
import numpy as np
from pathlib import Path
import asyncio
import torch
from datetime import datetime
import subprocess
import shutil

# Try to import TTS models
try:
    from TTS.api import TTS
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False
    print("⚠️  TTS not available. Install: pip install TTS")

# Try to import audio processing libraries
try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    print("⚠️  pydub not available. Install: pip install pydub")

# Supported formats
AUDIO_FORMATS = {'.wav', '.mp3', '.m4a', '.ogg', '.flac', '.aac', '.wma', '.opus'}
VIDEO_FORMATS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v', '.3gp'}
ALL_SUPPORTED_FORMATS = AUDIO_FORMATS | VIDEO_FORMATS

class FormatConverter:
    """Convert various audio/video formats to WAV for training"""
    
    @staticmethod
    def is_audio_format(file_path):
        """Check if file is audio format"""
        ext = Path(file_path).suffix.lower()
        return ext in AUDIO_FORMATS
    
    @staticmethod
    def is_video_format(file_path):
        """Check if file is video format"""
        ext = Path(file_path).suffix.lower()
        return ext in VIDEO_FORMATS
    
    @staticmethod
    def get_file_type(file_path):
        """Get file type: 'audio', 'video', or 'unknown'"""
        if FormatConverter.is_audio_format(file_path):
            return 'audio'
        elif FormatConverter.is_video_format(file_path):
            return 'video'
        return 'unknown'
    
    @staticmethod
    def convert_to_wav(input_file, output_file):
        """Convert any audio/video format to WAV"""
        try:
            file_type = FormatConverter.get_file_type(input_file)
            
            if file_type == 'unknown':
                return False, f"Unsupported format: {Path(input_file).suffix}"
            
            # For audio formats
            if file_type == 'audio':
                if PYDUB_AVAILABLE:
                    try:
                        audio = AudioSegment.from_file(input_file)
                        audio.export(output_file, format="wav")
                        return True, f"Converted to WAV"
                    except Exception as e:
                        # Fallback to ffmpeg
                        return FormatConverter._convert_with_ffmpeg(input_file, output_file)
                else:
                    return FormatConverter._convert_with_ffmpeg(input_file, output_file)
            
            # For video formats, extract audio first
            elif file_type == 'video':
                return FormatConverter._extract_audio_from_video(input_file, output_file)
        
        except Exception as e:
            return False, f"Conversion error: {str(e)}"
    
    @staticmethod
    def _convert_with_ffmpeg(input_file, output_file):
        """Convert using FFmpeg (fallback method)"""
        try:
            # Check if ffmpeg is available
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
            
            command = [
                'ffmpeg', '-i', input_file,
                '-acodec', 'pcm_s16le',
                '-ar', '22050',  # 22kHz sample rate (good for TTS)
                '-y',  # Overwrite output
                output_file
            ]
            
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                return True, "Converted with FFmpeg"
            else:
                return False, f"FFmpeg error: {result.stderr}"
        
        except FileNotFoundError:
            return False, "FFmpeg not installed. Install: choco install ffmpeg (Windows) or brew install ffmpeg (Mac)"
        except Exception as e:
            return False, f"FFmpeg conversion error: {str(e)}"
    
    @staticmethod
    def _extract_audio_from_video(video_file, output_wav):
        """Extract audio from video file"""
        try:
            # Check if ffmpeg is available
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
            
            command = [
                'ffmpeg', '-i', video_file,
                '-acodec', 'pcm_s16le',
                '-ar', '22050',  # 22kHz sample rate
                '-y',  # Overwrite output
                output_wav
            ]
            
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                return True, "Audio extracted from video"
            else:
                return False, f"FFmpeg error: {result.stderr}"
        
        except FileNotFoundError:
            return False, "FFmpeg not installed. Install: choco install ffmpeg (Windows) or brew install ffmpeg (Mac)"
        except Exception as e:
            return False, f"Video extraction error: {str(e)}"

class VoiceModelTrainer:
    """Train custom TTS voice models"""
    
    def __init__(self, model_dir="models"):
        self.model_dir = model_dir
        self.models_manifest = os.path.join(model_dir, "models_manifest.json")
        Path(model_dir).mkdir(exist_ok=True)
        self.load_manifest()
        self.converter = FormatConverter()
    
    def load_manifest(self):
        """Load trained models manifest"""
        if os.path.exists(self.models_manifest):
            with open(self.models_manifest, 'r') as f:
                self.models = json.load(f)
        else:
            self.models = {"trained_models": []}
    
    def save_manifest(self):
        """Save trained models manifest"""
        with open(self.models_manifest, 'w') as f:
            json.dump(self.models, f, indent=2)
    
    def process_training_files(self, training_dir):
        """
        Process all audio/video files and convert to WAV
        
        Args:
            training_dir: Directory containing audio/video files
            
        Returns:
            Tuple (success: bool, wav_files: list, message: str)
        """
        wav_processed_dir = os.path.join(training_dir, "_processed_wav")
        Path(wav_processed_dir).mkdir(exist_ok=True)
        
        wav_files = []
        errors = []
        
        # Get all supported format files
        for file_path in Path(training_dir).iterdir():
            if file_path.is_file() and file_path.suffix.lower() in ALL_SUPPORTED_FORMATS:
                
                # If already WAV, just copy it
                if file_path.suffix.lower() == '.wav':
                    output_wav = os.path.join(wav_processed_dir, file_path.name)
                    shutil.copy2(file_path, output_wav)
                    wav_files.append(output_wav)
                    print(f"  ✓ {file_path.name} (already WAV)")
                
                # Convert other formats
                else:
                    output_wav = os.path.join(wav_processed_dir, f"{file_path.stem}.wav")
                    success, message = self.converter.convert_to_wav(str(file_path), output_wav)
                    
                    if success and os.path.exists(output_wav):
                        wav_files.append(output_wav)
                        file_type = self.converter.get_file_type(str(file_path))
                        print(f"  ✓ {file_path.name} ({file_type.upper()} → WAV)")
                    else:
                        errors.append(f"Failed to convert {file_path.name}: {message}")
                        print(f"  ✗ {file_path.name} - {message}")
        
        if not wav_files:
            return False, [], f"No audio/video files found. Supported: {', '.join(sorted(ALL_SUPPORTED_FORMATS))}"
        
        message = f"Processed {len(wav_files)} files"
        if errors:
            message += f" ({len(errors)} errors)"
        
        return True, wav_files, message
    
    def train_xtts_voice(self, model_name, speaker_name, voice_samples_dir):
        """
        Train XTTS v2 model on voice samples (auto-converts formats)
        
        Args:
            model_name: Name for the trained model
            speaker_name: Character name/speaker identity
            voice_samples_dir: Directory containing audio/video files
        """
        if not TTS_AVAILABLE:
            return {"error": "TTS not installed", "success": False}
        
        try:
            print(f"\n{'='*60}")
            print(f"🎙️  Training XTTS Model: {model_name}")
            print(f"Speaker: {speaker_name}")
            print(f"{'='*60}\n")
            
            # Process and convert all audio/video files to WAV
            print("📁 Processing audio/video files...")
            success, wav_files, message = self.process_training_files(voice_samples_dir)
            
            if not success:
                return {
                    "error": message,
                    "supported_formats": sorted(ALL_SUPPORTED_FORMATS),
                    "success": False
                }
            
            print(f"\n✓ {message}")
            print(f"✓ Prepared {len(wav_files)} WAV files for training")
            
            # Initialize XTTS model
            model = TTS(
                model_name="tts_models/multilingual/multi-dataset/xtts_v2",
                gpu=torch.cuda.is_available()
            )
            
            print("✓ XTTS model loaded")
            
            # Use processed WAV directory for training
            wav_dir = os.path.join(voice_samples_dir, "_processed_wav")
            
            # Train on speaker voice
            model.train_speaker_encoder(
                output_path=os.path.join(self.model_dir, model_name),
                datasets_train=wav_dir,
                speaker_name=speaker_name,
            )
            
            # Save model info
            model_info = {
                "name": model_name,
                "speaker_name": speaker_name,
                "created": datetime.now().isoformat(),
                "samples_count": len(wav_files),
                "model_type": "xtts_v2",
                "path": os.path.join(self.model_dir, model_name),
                "status": "ready",
                "input_formats": list(set(Path(f).suffix.lower() for f in [str(p) for p in Path(voice_samples_dir).iterdir() if p.is_file()]))
            }
            
            self.models["trained_models"].append(model_info)
            self.save_manifest()
            
            print(f"\n✅ Model '{model_name}' trained successfully!")
            return {"success": True, "model": model_info}
            
        except Exception as e:
            print(f"❌ Training failed: {e}")
            return {"error": str(e), "success": False}
    
    def train_glow_tts(self, model_name, speaker_name, training_data):
        """
        Train Glow-TTS model (faster, lighter)
        Supports multiple audio/video formats
        
        Args:
            model_name: Name for the trained model
            speaker_name: Character name
            training_data: Path to training dataset
        """
        if not TTS_AVAILABLE:
            return {"error": "TTS not installed", "success": False}
        
        try:
            print(f"\n{'='*60}")
            print(f"🎙️  Training Glow-TTS Model: {model_name}")
            print(f"Speaker: {speaker_name}")
            print(f"{'='*60}\n")
            
            # Process and convert all audio/video files to WAV
            print("📁 Processing audio/video files...")
            success, wav_files, message = self.process_training_files(training_data)
            
            if not success:
                return {
                    "error": message,
                    "supported_formats": sorted(ALL_SUPPORTED_FORMATS),
                    "success": False
                }
            
            print(f"\n✓ {message}")
            print(f"✓ Prepared {len(wav_files)} WAV files for training")
            
            # Initialize Glow-TTS model
            model = TTS(
                model_name="tts_models/en/ljspeech/glow-tts",
                gpu=torch.cuda.is_available()
            )
            
            print("✓ Glow-TTS model loaded")
            
            # Use processed WAV directory for training
            wav_dir = os.path.join(training_data, "_processed_wav")
            
            # Fine-tune on speaker data
            model.train_on_dataset(
                output_path=os.path.join(self.model_dir, model_name),
                dataset_name=speaker_name,
                dataset_path=wav_dir
            )
            
            model_info = {
                "name": model_name,
                "speaker_name": speaker_name,
                "created": datetime.now().isoformat(),
                "samples_count": len(wav_files),
                "model_type": "glow_tts",
                "path": os.path.join(self.model_dir, model_name),
                "status": "ready",
                "input_formats": list(set(Path(f).suffix.lower() for f in [str(p) for p in Path(training_data).iterdir() if p.is_file()]))
            }
            
            self.models["trained_models"].append(model_info)
            self.save_manifest()
            
            print(f"\n✅ Model '{model_name}' trained successfully!")
            return {"success": True, "model": model_info}
            
        except Exception as e:
            print(f"❌ Training failed: {e}")
            return {"error": str(e), "success": False}
    
    def list_trained_models(self):
        """Get list of all trained models"""
        return self.models["trained_models"]
    
    def get_model(self, model_name):
        """Get specific trained model info"""
        for model in self.models["trained_models"]:
            if model["name"] == model_name:
                return model
        return None
    
    def delete_model(self, model_name):
        """Delete a trained model"""
        import shutil
        
        try:
            model = self.get_model(model_name)
            if not model:
                return {"error": f"Model '{model_name}' not found", "success": False}
            
            # Remove model directory
            model_path = model["path"]
            if os.path.exists(model_path):
                shutil.rmtree(model_path)
            
            # Update manifest
            self.models["trained_models"] = [
                m for m in self.models["trained_models"] 
                if m["name"] != model_name
            ]
            self.save_manifest()
            
            print(f"✓ Model '{model_name}' deleted")
            return {"success": True}
            
        except Exception as e:
            return {"error": str(e), "success": False}


# Example usage
if __name__ == "__main__":
    trainer = VoiceModelTrainer()
    
    print("\n" + "="*60)
    print("🎙️  AI VOICE MODEL TRAINER")
    print("="*60 + "\n")
    
    # Show menu
    print("Available commands:")
    print("1. train_xtts <model_name> <speaker_name> <voice_samples_dir>")
    print("2. train_glow <model_name> <speaker_name> <training_data_dir>")
    print("3. list_models")
    print("4. get_model <model_name>")
    print("5. delete_model <model_name>")
    print("\nExample:")
    print("  python train_model.py train_xtts my_voice alex voice_samples/")
    
    import sys
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "train_xtts" and len(sys.argv) == 5:
            result = trainer.train_xtts_voice(sys.argv[2], sys.argv[3], sys.argv[4])
            print(f"\n{json.dumps(result, indent=2)}")
        
        elif command == "train_glow" and len(sys.argv) == 5:
            result = trainer.train_glow_tts(sys.argv[2], sys.argv[3], sys.argv[4])
            print(f"\n{json.dumps(result, indent=2)}")
        
        elif command == "list_models":
            models = trainer.list_trained_models()
            print(f"\nTrained Models: {len(models)}")
            for model in models:
                print(f"  • {model['name']} ({model['speaker_name']})")
        
        elif command == "get_model" and len(sys.argv) == 3:
            model = trainer.get_model(sys.argv[2])
            if model:
                print(f"\n{json.dumps(model, indent=2)}")
            else:
                print(f"Model '{sys.argv[2]}' not found")
        
        elif command == "delete_model" and len(sys.argv) == 3:
            result = trainer.delete_model(sys.argv[2])
            print(f"\n{json.dumps(result, indent=2)}")
