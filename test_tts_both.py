"""
Test script for TTS engines
Tests: pyttsx3 (Python 3.13) and XTTS v2 (Python 3.10 venv)
"""

import sys
from pathlib import Path

def test_pyttsx3():
    """Test pyttsx3 TTS engine"""
    print("\n" + "="*50)
    print("Testing pyttsx3 (Python 3.13)")
    print("="*50)
    
    try:
        import pyttsx3
        
        # Initialize engine
        engine = pyttsx3.init()
        
        # Set properties
        engine.setProperty('rate', 150)
        engine.setProperty('volume', 0.9)
        
        # List voices
        voices = engine.getProperty('voices')
        print(f"\n✓ pyttsx3 initialized successfully")
        print(f"✓ Found {len(voices)} available voices:")
        for i, voice in enumerate(voices):
            print(f"  [{i}] {voice.name}")
        
        # Generate test speech
        test_text = "This is a test of the pyttsx3 text to speech engine."
        output_path = Path("outputs/pyttsx3/test_output.wav")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        engine.save_to_file(test_text, str(output_path))
        engine.runAndWait()
        
        if output_path.exists():
            print(f"\n✓ Test audio generated: {output_path}")
            print(f"✓ File size: {output_path.stat().st_size} bytes")
            return True
        else:
            print(f"✗ Failed to generate audio file")
            return False
            
    except ImportError as e:
        print(f"✗ pyttsx3 not installed: {e}")
        return False
    except Exception as e:
        print(f"✗ Error testing pyttsx3: {e}")
        return False


def test_xtts():
    """Test XTTS v2 engine"""
    print("\n" + "="*50)
    print("Testing XTTS v2 (Python 3.10 venv)")
    print("="*50)
    
    venv_path = Path("venv_xtts")
    
    if not venv_path.exists():
        print(f"✗ Virtual environment not found: {venv_path}")
        print("  Please run: .\\setup_xtts_py310.ps1")
        return False
    
    try:
        # Try importing from the venv
        sys.path.insert(0, str(venv_path / "Lib" / "site-packages"))
        
        from TTS.api import TTS
        
        print("✓ TTS imported successfully from venv_xtts")
        
        # Initialize XTTS v2 model
        print("✓ Initializing XTTS v2 model (this may take a minute on first run)...")
        tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2", gpu=True, progress_bar=True)
        
        # Generate test speech
        test_text = "This is a test of the XTTS v2 text to speech engine."
        output_path = Path("outputs/xtts/test_output.wav")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        print("✓ Generating test audio...")
        tts.tts_to_file(text=test_text, file_path=str(output_path), speaker_wav=None, language="en")
        
        if output_path.exists():
            print(f"\n✓ Test audio generated: {output_path}")
            print(f"✓ File size: {output_path.stat().st_size} bytes")
            return True
        else:
            print(f"✗ Failed to generate audio file")
            return False
            
    except ImportError as e:
        print(f"✗ TTS not installed in venv: {e}")
        return False
    except Exception as e:
        print(f"✗ Error testing XTTS: {e}")
        return False
    finally:
        sys.path.pop(0)


if __name__ == "__main__":
    print("\n🎙️  TTS ENGINE TEST SUITE")
    
    pyttsx3_ok = test_pyttsx3()
    xtts_ok = test_xtts()
    
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    print(f"pyttsx3 (Python 3.13): {'✓ PASS' if pyttsx3_ok else '✗ FAIL'}")
    print(f"XTTS v2 (Python 3.10): {'✓ PASS' if xtts_ok else '✗ FAIL'}")
    
    if pyttsx3_ok or xtts_ok:
        print("\n✓ At least one TTS engine is ready!")
    else:
        print("\n✗ No TTS engines available. Please check setup instructions.")
