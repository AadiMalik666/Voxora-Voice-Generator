# Voice Cloning Service
# Uses training samples to clone voices for trained models

import os
import json
from pathlib import Path
from pydub import AudioSegment
import edge_tts
import asyncio

class VoiceCloner:
    """
    Voice cloning service that uses training samples to generate similar voices.
    Falls back to standard TTS if voice cloning not available.
    """
    
    def __init__(self, models_dir):
        self.models_dir = models_dir
        self.training_samples_dir = os.path.join(models_dir, 'training_samples')
        
    async def generate_with_trained_voice(self, text, trained_model_name, language="en", output_file=None):
        """
        Generate speech using a trained model's voice characteristics.
        
        Args:
            text: Text to convert to speech
            trained_model_name: Name of trained model
            language: Language code (en, es, fr, etc.)
            output_file: Optional output file path
            
        Returns:
            Path to generated audio file or None
        """
        
        if output_file is None:
            output_file = f"outputs/voice_{trained_model_name}_{language}_cloned.mp3"
        
        try:
            # Load model metadata
            meta_file = os.path.join(self.models_dir, f'{trained_model_name}_meta.json')
            if not os.path.exists(meta_file):
                print(f"Model metadata not found: {meta_file}")
                return None
                
            with open(meta_file, 'r') as f:
                model_meta = json.load(f)
            
            print(f"🎙️ Cloning voice for: {trained_model_name}")
            
            # Get training samples
            samples_dir = os.path.join(self.training_samples_dir, trained_model_name)
            if not os.path.exists(samples_dir):
                print(f"Training samples not found: {samples_dir}")
                return None
            
            # List audio files
            audio_files = []
            for ext in ['.wav', '.mp3', '.m4a', '.ogg', '.flac']:
                audio_files.extend(Path(samples_dir).glob(f'*{ext}'))
            
            if not audio_files:
                print(f"No training samples found in {samples_dir}")
                return None
            
            print(f"  Found {len(audio_files)} training samples")
            
            # Try voice cloning with TTS if available
            try:
                from TTS.api import TTS as TTS_Engine
                
                print(f"  Using XTTS for voice cloning...")
                model = TTS_Engine(model_name="tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
                
                os.makedirs(os.path.dirname(output_file) or "outputs", exist_ok=True)
                
                # Use first training sample as reference
                ref_audio = str(audio_files[0])
                
                print(f"  Reference audio: {ref_audio}")
                print(f"  Generating speech...")
                
                model.tts_to_file(
                    text=text,
                    file_path=output_file,
                    speaker_wav=ref_audio,
                    language=language
                )
                
                if os.path.exists(output_file):
                    print(f"✓ Voice cloned: {output_file}")
                    return output_file
                    
            except ImportError:
                print(f"  TTS not available for voice cloning, using fallback...")
            except Exception as e:
                print(f"  Voice cloning error: {e}, using fallback...")
            
            # Fallback: Use speaker name to select similar voice
            print(f"  Using voice characteristics fallback...")
            speaker_name = model_meta.get('speaker_name', 'default')
            
            # Map speaker characteristics to voice
            voice = self._get_voice_by_characteristics(speaker_name, language)
            
            os.makedirs(os.path.dirname(output_file) or "outputs", exist_ok=True)
            
            communicate = edge_tts.Communicate(text=text, voice=voice)
            await communicate.save(output_file)
            
            if os.path.exists(output_file):
                print(f"✓ Generated with fallback voice: {output_file}")
                return output_file
            
            return None
            
        except Exception as e:
            print(f"Error in voice cloning: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _get_voice_by_characteristics(self, speaker_name, language):
        """
        Select an appropriate voice based on speaker name and language.
        """
        # Map speaker names to voice characteristics
        speaker_lower = speaker_name.lower()
        
        # Voice mapping for languages
        voice_map = {
            'en': {
                'male': ['en-US-GuyNeural', 'en-US-ArthurNeural', 'en-AU-WilliamNeural'],
                'female': ['en-US-AriaNeural', 'en-US-AmberNeural', 'en-AU-NatashaNeural'],
                'deep': 'en-US-AmericaNeural',
                'witch': 'en-US-AriaNeural'  # Witches -> Aria (neutral)
            },
            'es': {
                'male': ['es-ES-AlvaroNeural'],
                'female': ['es-ES-ElviraNeural']
            },
            'fr': {
                'male': ['fr-FR-HenriNeural'],
                'female': ['fr-FR-DeniseNeural']
            },
            'de': {
                'male': ['de-DE-ConradNeural'],
                'female': ['de-DE-KatjaNeural']
            }
        }
        
        # Get language voices
        lang_voices = voice_map.get(language, voice_map['en'])
        
        # Try to match speaker characteristics
        if 'witch' in speaker_lower or 'female' in speaker_lower or 'woman' in speaker_lower:
            voices = lang_voices.get('female', list(lang_voices.values())[0])
            if isinstance(voices, list):
                return voices[0]
            return voices
        elif 'male' in speaker_lower or 'man' in speaker_lower:
            voices = lang_voices.get('male', list(lang_voices.values())[0])
            if isinstance(voices, list):
                return voices[0]
            return voices
        elif 'deep' in speaker_lower:
            return lang_voices.get('deep', list(lang_voices.values())[0])
        
        # Default to first available voice
        default_voices = list(lang_voices.values())[0]
        if isinstance(default_voices, list):
            return default_voices[0]
        return default_voices


# Create global instance
voice_cloner = None

def init_voice_cloner(models_dir):
    """Initialize the voice cloner"""
    global voice_cloner
    voice_cloner = VoiceCloner(models_dir)
    return voice_cloner

if __name__ == "__main__":
    # Test
    cloner = VoiceCloner("models")
    
    async def test():
        result = await cloner.generate_with_trained_voice(
            "Hello, this is a test of voice cloning",
            "witches",
            "en"
        )
        print(f"Result: {result}")
    
    asyncio.run(test())
