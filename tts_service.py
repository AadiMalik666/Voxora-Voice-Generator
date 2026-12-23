# Lightweight TTS Service - Compatible with Python 3.13
# Falls back to edge-tts for cloud-based synthesis

import asyncio
import edge_tts
from pathlib import Path
import os

class TTSService:
    """
    Lightweight TTS service that works with any Python version.
    Uses edge-tts (cloud-based) for reliability.
    """
    
    def __init__(self):
        self.available = True
        print("✓ TTS Service initialized (edge-tts mode)")
    
    async def generate_speech(self, text, voice, output_path):
        """
        Generate speech using edge-tts
        
        Args:
            text: Text to convert to speech
            voice: Voice code (e.g., 'en-US-AriaNeural')
            output_path: Where to save the MP3 file
        
        Returns:
            dict with success status
        """
        try:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            communicate = edge_tts.Communicate(text=text, voice=voice)
            await communicate.save(output_path)
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return {
                    "success": True,
                    "file": output_path,
                    "size_bytes": os.path.getsize(output_path)
                }
            else:
                return {"success": False, "error": "Generated file is empty"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def cloning_generate(self, text, voice_sample_path, output_path, language="en"):
        """
        Generate speech with voice cloning (if available)
        Falls back to standard edge-tts if cloning not available
        
        Args:
            text: Text to convert to speech
            voice_sample_path: Path to voice sample WAV file
            output_path: Where to save the MP3 file
            language: Language code
        
        Returns:
            dict with success status
        """
        try:
            # Try XTTS if available
            try:
                from TTS.api import TTS as TTS_Engine
                model = TTS_Engine(model_name="tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
                
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                
                model.tts_to_file(
                    text=text,
                    file_path=output_path,
                    speaker_wav=voice_sample_path,
                    language=language
                )
                
                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    return {
                        "success": True,
                        "file": output_path,
                        "method": "XTTS_cloning",
                        "size_bytes": os.path.getsize(output_path)
                    }
            except (ImportError, Exception) as e:
                print(f"XTTS not available, falling back to edge-tts: {e}")
            
            # Fallback to standard edge-tts
            voice = "en-US-AriaNeural"
            return await self.generate_speech(text, voice, output_path)
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_status(self):
        """Get TTS service status"""
        return {
            "available": True,
            "type": "edge-tts",
            "description": "Cloud-based TTS (works with any Python version)",
            "supports_cloning": False,
            "supports_training": True
        }


# Create global instance
tts_service = TTSService()

if __name__ == "__main__":
    # Test the service
    async def test():
        result = await tts_service.generate_speech(
            "Hello, this is a test of the TTS service",
            "en-US-AriaNeural",
            "test_output.mp3"
        )
        print(result)
    
    asyncio.run(test())
