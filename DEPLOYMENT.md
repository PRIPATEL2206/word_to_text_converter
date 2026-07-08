# Voice2Cursor - Deployment Guide

## Development Setup

### Prerequisites
- Windows 10/11 (64-bit)
- Python 3.12+ (from python.org, NOT Windows Store)
- Git
- Microphone

### Quick Start
```bash
# 1. Clone repository
git clone <repo-url>
cd voice2cursor

# 2. Run setup script
python scripts/setup_env.py

# 3. Activate virtual environment
.venv\Scripts\activate

# 4. Download speech model
python scripts/install_model.py base

# 5. Run application
python -m src.main
```

## Building Executable

### Standard Build
```bash
# Activate venv
.venv\Scripts\activate

# Build
python scripts/build.py
```

Output: `dist/Voice2Cursor.exe`

### Custom PyInstaller Build
```bash
pyinstaller --name Voice2Cursor ^
    --onefile ^
    --windowed ^
    --icon resources/icon.ico ^
    --add-data "resources;resources" ^
    --hidden-import PyQt6 ^
    --hidden-import faster_whisper ^
    --collect-all faster_whisper ^
    --collect-all ctranslate2 ^
    src/main.py
```

## Distribution

### Installer (Recommended)
Use NSIS or Inno Setup to create a proper Windows installer:

1. Build the exe: `python scripts/build.py`
2. Create installer script
3. Include: exe, resources, model files, Visual C++ Redistributable

### Portable
Zip `dist/` folder with:
- Voice2Cursor.exe
- resources/ folder
- .env.example
- README.md

## Running Tests
```bash
# All tests
pytest

# With coverage
pytest --cov=src --cov-report=html

# Specific test file
pytest tests/unit/test_models.py -v

# Integration tests
pytest tests/integration/ -v
```

## Configuration

### Speech Models
| Model | Size | Speed | Accuracy | RAM |
|-------|------|-------|----------|-----|
| tiny | 75 MB | Fastest | Fair | ~1 GB |
| base | 142 MB | Fast | Good | ~1 GB |
| small | 466 MB | Medium | Great | ~2 GB |
| medium | 1.5 GB | Slow | Excellent | ~5 GB |
| large-v3 | 3 GB | Slowest | Best | ~10 GB |

**Recommended: `base` for most users, `small` for accuracy.**

### Auto-Start with Windows
1. Create shortcut to Voice2Cursor.exe
2. Press Win+R → `shell:startup`
3. Place shortcut in Startup folder

Or enable "Start with Windows" in Settings.

## Troubleshooting

### Common Issues

**"No microphone found"**
- Check Windows Sound Settings → Input
- Ensure microphone permissions are enabled
- Try: Settings → Privacy → Microphone → Allow apps

**"Model loading failed"**
- Run: `python scripts/install_model.py base`
- Check disk space (models need 100MB-3GB)
- Try CPU mode: set WHISPER_DEVICE=cpu in .env

**"Paste not working in app X"**
- Some apps block simulated keyboard input
- Try Clipboard Only mode (Ctrl+Alt+M to toggle)
- Run Voice2Cursor as Administrator

**"High CPU usage"**
- Use `tiny` or `base` model
- Increase chunk_duration_ms in settings
- Ensure WHISPER_DEVICE=cpu and COMPUTE_TYPE=int8

## Architecture Notes

### Thread Safety
- Audio capture runs in sounddevice callback thread
- Speech recognition uses asyncio thread pool
- UI updates use Qt signals (thread-safe)
- Clipboard/keyboard operations run on main thread

### Memory Management
- Audio buffer limited to 100 chunks (~3 seconds)
- Old chunks dropped if processing is slow
- Model stays loaded in memory for fast inference
- History uses SQLite with automatic cleanup
