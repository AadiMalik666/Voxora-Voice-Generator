import urllib.request
import urllib.parse
import json
import os

# Test the /generate endpoint with demo audio
print("Testing /generate endpoint...\n")

try:
    # First, create a test voice file (simple binary data)
    test_voice_path = "test_voice_sample.wav"
    with open(test_voice_path, 'wb') as f:
        # Write a minimal WAV header
        f.write(b'RIFF')
        f.write((36).to_bytes(4, 'little'))  # File size - 8
        f.write(b'WAVE')
        f.write(b'fmt ')
        f.write((16).to_bytes(4, 'little'))  # Chunk size
        f.write((1).to_bytes(2, 'little'))   # Audio format (PCM)
        f.write((1).to_bytes(2, 'little'))   # Channels
        f.write((16000).to_bytes(4, 'little'))  # Sample rate
        f.write((32000).to_bytes(4, 'little'))  # Byte rate
        f.write((2).to_bytes(2, 'little'))   # Block align
        f.write((16).to_bytes(2, 'little'))  # Bits per sample
        f.write(b'data')
        f.write((0).to_bytes(4, 'little'))   # Data size
    
    print(f"✓ Created test voice file: {test_voice_path}")
    
    # Prepare the request
    boundary = '----testboundary'
    body = []
    
    # Add form fields
    body.append(f'--{boundary}'.encode())
    body.append(b'Content-Disposition: form-data; name="text"')
    body.append(b'')
    body.append(b'Hello, this is a test voice generation')
    
    body.append(f'--{boundary}'.encode())
    body.append(b'Content-Disposition: form-data; name="character_id"')
    body.append(b'')
    body.append(b'1')
    
    body.append(f'--{boundary}'.encode())
    body.append(b'Content-Disposition: form-data; name="language"')
    body.append(b'')
    body.append(b'en')
    
    body.append(f'--{boundary}'.encode())
    body.append(b'Content-Disposition: form-data; name="model"')
    body.append(b'')
    body.append(b'xtts')
    
    # Add file
    body.append(f'--{boundary}'.encode())
    body.append(b'Content-Disposition: form-data; name="voice"; filename="test_voice.wav"')
    body.append(b'Content-Type: audio/wav')
    body.append(b'')
    with open(test_voice_path, 'rb') as f:
        body.append(f.read())
    
    body.append(f'--{boundary}--'.encode())
    body.append(b'')
    
    body_bytes = b'\r\n'.join(body)
    
    # Make the request
    req = urllib.request.Request(
        'http://127.0.0.1:8000/generate',
        data=body_bytes,
        headers={
            'Content-Type': f'multipart/form-data; boundary={boundary}'
        }
    )
    
    print("Sending request to /generate endpoint...")
    with urllib.request.urlopen(req, timeout=30) as response:
        print(f"✓ Response status: {response.status}")
        print(f"✓ Content-Type: {response.headers.get('content-type')}")
        print(f"✓ Character: {response.headers.get('X-Character')}")
        print(f"✓ Language: {response.headers.get('X-Language')}")
        print(f"✓ Model: {response.headers.get('X-Model')}")
        
        # Save the response
        audio_data = response.read()
        output_file = "test_output.mp3"
        with open(output_file, 'wb') as f:
            f.write(audio_data)
        
        print(f"✓ Audio file saved: {output_file}")
        print(f"✓ File size: {len(audio_data)} bytes")
        print("\n✅ Generate endpoint working correctly!")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    # Clean up
    if os.path.exists(test_voice_path):
        os.remove(test_voice_path)
        print(f"✓ Cleaned up test file")
