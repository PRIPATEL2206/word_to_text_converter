# Voice2Cursor 🎤➡️⌨️

A production-ready Windows desktop application that continuously listens to your microphone, converts speech to text, and automatically types it wherever your cursor is focused.

## Features

- **Real-time Speech-to-Text** — Near-instant transcription using Faster-Whisper
- **Auto-Paste Anywhere** — Types text into any focused application (VS Code, Notepad, Teams, Outlook, browsers)
- **Multiple Dictation Modes** — Immediate paste, clipboard-only, or preview-before-paste
- **Global Hotkeys** — Control from anywhere without switching windows
- **System Tray** — Lightweight background operation
- **History & Search** — Full history with search, copy, export
- **Privacy-First** — Local-first with offline speech recognition
- **Extensible** — Plugin architecture for speech providers

## Quick Start

### Prerequisites
- Windows 10/11
- Python 3.12+
- Microphone

### Installation

```bash
# Clone
git clone <repo-url>
cd voice2cursor

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy config
copy .env.example .env

# Run
python -m src.main
```

### Build Executable

```bash
python scripts/build.py
# Output: dist/Voice2Cursor.exe
```

## Hotkeys

| Action | Shortcut |
|--------|----------|
| Start Listening | Ctrl+Alt+S |
| Stop Listening | Ctrl+Alt+X |
| Pause | Ctrl+Alt+P |
| Resume | Ctrl+Alt+R |
| Toggle Mode | Ctrl+Alt+M |

## Dictation Modes

| Mode | Behavior |
|------|----------|
| **Immediate** | Speech → Clipboard → Auto-paste |
| **Clipboard Only** | Speech → Clipboard (manual paste) |
| **Preview** | Speech → Preview window → Approve → Paste |

## Architecture

```
src/
├── domain/          # Business models, interfaces, events
├── application/     # Use cases, services, orchestration
├── infrastructure/  # Audio, clipboard, keyboard, storage
├── providers/       # Speech recognition implementations
├── ui/              # PyQt6 windows, widgets, system tray
├── settings/        # Configuration management
└── history/         # History storage and retrieval
```

## Speech Providers

| Provider | Type | Quality | Speed |
|----------|------|---------|-------|
| Faster-Whisper | Local | ★★★★★ | ★★★★ |
| Windows Speech | Local | ★★★ | ★★★★★ |
| Azure Speech | Cloud | ★★★★★ | ★★★★★ |
| OpenAI Whisper | Cloud | ★★★★★ | ★★★ |

## License

MIT
