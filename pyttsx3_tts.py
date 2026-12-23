"""
pyttsx3 TTS Engine - Works on Python 3.13
Local, offline text-to-speech synthesis
"""

import pyttsx3
import os
from pathlib import Path

class PyTTSXEngine:
    def __init__(self, rate=150, volume=0.9):
        """Initialize pyttsx3 TTS engine"""
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)
        self.output_dir = Path("outputs/pyttsx3")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def speak(self, text, filename=None, save_file=True):
        """
        Generate speech from text
        
        Args:
            text: Text to convert to speech
            filename: Output filename (without extension)
            save_file: Whether to save to audio file
        
        Returns:
            Path to saved audio file if save_file=True
        """
        if save_file:
            if not filename:
                import time
                filename = f"speech_{int(time.time())}"
            
            audio_path = self.output_dir / f"{filename}.wav"
            self.engine.save_to_file(text, str(audio_path))
            self.engine.runAndWait()
            
            print(f"✓ Audio saved: {audio_path}")
            return str(audio_path)
        else:
            self.engine.say(text)
            self.engine.runAndWait()
    
    def set_voice(self, voice_index=0):
        """Set voice (0=male, 1=female on most systems)"""
        voices = self.engine.getProperty('voices')
        if voice_index < len(voices):
            self.engine.setProperty('voice', voices[voice_index].id)
            print(f"✓ Voice set to: {voices[voice_index].name}")
    
    def list_voices(self):
        """List available voices"""
        voices = self.engine.getProperty('voices')
        print("\nAvailable voices:")
        for i, voice in enumerate(voices):
            print(f"  {i}: {voice.name}")


if __name__ == "__main__":
    # Example usage
    tts = PyTTSXEngine()
    
    # List available voices
    tts.list_voices()
    
    # Generate speech
    sample_text = "Hello! This is a text to speech test using pyttsx3."
    tts.speak(sample_text, filename="test_pyttsx3")
