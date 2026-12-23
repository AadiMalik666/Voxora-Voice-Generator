$ErrorActionPreference = "Stop"

Write-Host "=== Setting up Python 3.10 virtual environment for XTTS v2 ===" -ForegroundColor Cyan

# Check if Python 3.10 is already installed
try {
    $py310 = & python --version 2>&1 | Select-String "3.10"
    if ($py310) {
        Write-Host "Python 3.10 is already installed" -ForegroundColor Green
    }
} catch {
    Write-Host "Python 3.10 not found. Installing from Microsoft Store..." -ForegroundColor Yellow
    Start-Process ms-windows-store://pdp/?ProductId=9NRWMJP3717K
    Write-Host "Please complete the Microsoft Store installation, then run this script again."
    exit 1
}

# Create venv for Python 3.10
Write-Host "Creating virtual environment..." -ForegroundColor Cyan
python -m venv venv_xtts

# Activate venv
Write-Host "Activating virtual environment..." -ForegroundColor Cyan
& .\venv_xtts\Scripts\Activate.ps1

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Cyan
python -m pip install --upgrade pip

# Install XTTS v2 and dependencies
Write-Host "Installing TTS (XTTS v2) and torch..." -ForegroundColor Cyan
pip install TTS torch torchaudio

# Verify installation
Write-Host "Verifying installation..." -ForegroundColor Cyan
python -c "from TTS.api import TTS; print('✓ TTS imported successfully')"
python -c "import torch; print(f'✓ PyTorch version: {torch.__version__}')"

Write-Host "`n=== Setup complete! ===" -ForegroundColor Green
Write-Host "To use XTTS v2, activate the venv with: .\venv_xtts\Scripts\Activate.ps1" -ForegroundColor Yellow
