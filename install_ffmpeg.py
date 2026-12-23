import requests
import zipfile
import os
from pathlib import Path
import shutil

# Create ffmpeg directory
ffmpeg_dir = Path("C:/ffmpeg")
ffmpeg_dir.mkdir(exist_ok=True)

# Download portable FFmpeg
url = "https://github.com/GyanD/codexffmpeg/releases/download/8.1/ffmpeg-8.1-essentials_build.zip"
zip_path = ffmpeg_dir / "ffmpeg.zip"

print(f"Downloading FFmpeg from GitHub...")
try:
    response = requests.get(url, timeout=120, stream=True)
    total_size = int(response.headers.get('content-length', 0))
    downloaded = 0
    
    with open(zip_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size:
                    percent = (downloaded / total_size) * 100
                    print(f"Downloaded: {percent:.1f}%", end='\r')
    
    print(f"\n✓ Downloaded successfully ({downloaded / 1024 / 1024:.1f} MB)")
    
    print("Extracting...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(ffmpeg_dir)
    print("✓ Extracted successfully")
    
    # Find the bin directory
    bin_paths = list(ffmpeg_dir.glob("**/bin"))
    if bin_paths:
        bin_path = bin_paths[0]
        print(f"✓ FFmpeg bin found at: {bin_path}")
        
        # Test ffmpeg
        import subprocess
        try:
            result = subprocess.run([str(bin_path / "ffmpeg.exe"), "-version"], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print("✓ FFmpeg is working!")
                print(f"\nAdd this to your PATH environment variable:")
                print(f"{bin_path}")
        except Exception as e:
            print(f"Could not test FFmpeg: {e}")
    
    # Clean up zip
    zip_path.unlink()
    print(f"✓ Setup complete!")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
