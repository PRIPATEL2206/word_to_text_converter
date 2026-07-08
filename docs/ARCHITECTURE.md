# Voice2Cursor - Project Architecture & Implementation Plan

## Complete Project Structure

```
voice2cursor/
├── src/
│   ├── __init__.py
│   ├── __main__.py                    # python -m src entry
│   ├── main.py                        # Application entry point
│   │
│   ├── domain/                        # Core business logic (no dependencies)
│   │   ├── __init__.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── enums.py              # ListeningState, DictationMode, SpeechProvider
│   │   │   ├── transcription.py      # Transcription, TranscriptionSegment
│   │   │   ├── audio.py             # AudioChunk, AudioDevice, AudioConfig
│   │   │   └── settings.py          # AppSettings, HotkeyConfig, etc.
│   │   ├── interfaces/               # Abstract interfaces (ports)
│   │   │   ├── __init__.py
│   │   │   ├── speech_provider.py    # ISpeechProvider
│   │   │   ├── audio_capture.py      # IAudioCapture
│   │   │   ├── clipboard_service.py  # IClipboardService
│   │   │   ├── keyboard_service.py   # IKeyboardService
│   │   │   ├── history_repository.py # IHistoryRepository
│   │   │   └── settings_repository.py# ISettingsRepository
│   │   └── events/
│   │       ├── __init__.py
│   │       └── event_bus.py          # EventBus, Event, Events constants
│   │
│   ├── application/                   # Use cases & orchestration
│   │   ├── __init__.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── dictation_service.py  # Core pipeline orchestrator
│   │       ├── hotkey_service.py     # Global hotkey management
│   │       ├── app_controller.py     # Main application controller
│   │       └── dependency_container.py# IoC container
│   │
│   ├── infrastructure/                # Interface implementations
│   │   ├── __init__.py
│   │   ├── audio/
│   │   │   ├── __init__.py
│   │   │   ├── sounddevice_capture.py # Microphone capture
│   │   │   └── vad.py               # Voice Activity Detection
│   │   ├── clipboard/
│   │   │   ├── __init__.py
│   │   │   └── win_clipboard.py     # Windows clipboard ops
│   │   ├── keyboard/
│   │   │   ├── __init__.py
│   │   │   └── keyboard_service.py  # Hotkeys & paste simulation
│   │   └── storage/
│   │       ├── __init__.py
│   │       ├── sqlite_history.py    # SQLite history with FTS
│   │       └── json_settings.py     # JSON settings file
│   │
│   ├── providers/                     # Speech recognition providers
│   │   ├── __init__.py
│   │   ├── provider_factory.py       # Factory + auto-registration
│   │   ├── faster_whisper/
│   │   │   ├── __init__.py
│   │   │   └── provider.py          # Local Whisper (default)
│   │   ├── windows_speech/
│   │   │   ├── __init__.py
│   │   │   └── provider.py          # Windows SAPI
│   │   ├── azure_speech/
│   │   │   ├── __init__.py
│   │   │   └── provider.py          # Azure cloud
│   │   └── openai_whisper/
│   │       ├── __init__.py
│   │       └── provider.py          # OpenAI API
│   │
│   └── ui/                            # PyQt6 user interface
│       ├── __init__.py
│       ├── styles/
│       │   ├── __init__.py
│       │   └── theme.py             # Dark theme stylesheet
│       ├── widgets/
│       │   ├── __init__.py
│       │   ├── audio_level_widget.py # VU meter
│       │   └── status_indicator.py  # Pulsing status dot
│       └── windows/
│           ├── __init__.py
│           ├── main_window.py       # Main window + system tray
│           └── settings_window.py   # Settings dialog
│
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── test_models.py
│   │   ├── test_event_bus.py
│   │   ├── test_vad.py
│   │   ├── test_clipboard.py
│   │   └── test_settings.py
│   ├── integration/
│   │   ├── __init__.py
│   │   └── test_dictation_pipeline.py
│   └── e2e/
│       └── __init__.py
│
├── scripts/
│   ├── build.py                      # PyInstaller build
│   ├── setup_env.py                  # Dev environment setup
│   └── install_model.py              # Download Whisper model
│
├── resources/                         # App resources
│   └── (icon.ico goes here)
│
├── docs/
│   └── ARCHITECTURE.md               # This file
│
├── requirements.txt
├── pyproject.toml
├── setup.cfg
├── .env.example
├── .gitignore
├── voice2cursor.spec                  # PyInstaller spec
├── DEPLOYMENT.md
└── README.md
```

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        UI Layer (PyQt6)                            │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────────┐  │
│  │ MainWindow  │  │ SettingsWin  │  │ System Tray + Hotkeys  │  │
│  └──────┬──────┘  └──────┬───────┘  └───────────┬────────────┘  │
└─────────┼────────────────┼───────────────────────┼───────────────┘
          │                │                       │
          ▼                ▼                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                    Application Layer                               │
│  ┌─────────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │DictationService │  │HotkeyService │  │  AppController   │    │
│  └────────┬────────┘  └──────────────┘  └──────────────────┘    │
│           │                                                       │
│  ┌────────┴──────────────────────────────────────────────┐       │
│  │              Event Bus (pub/sub)                        │       │
│  └────────────────────────────────────────────────────────┘       │
└──────────────────────────────────────────────────────────────────┘
          │                │                       │
          ▼                ▼                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                    Domain Layer (Pure)                             │
│  ┌────────────┐  ┌──────────────┐  ┌─────────────────────────┐  │
│  │   Models   │  │  Interfaces  │  │   Events & Constants    │  │
│  └────────────┘  └──────────────┘  └─────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
          │                │                       │
          ▼                ▼                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                 Infrastructure Layer                               │
│  ┌────────────┐  ┌──────────────┐  ┌────────────┐ ┌──────────┐ │
│  │   Audio    │  │  Clipboard   │  │  Keyboard  │ │ Storage  │ │
│  │ Capture+VAD│  │  Win API     │  │  Simulate  │ │ SQLite+  │ │
│  └────────────┘  └──────────────┘  └────────────┘ │ JSON     │ │
│                                                     └──────────┘ │
│  ┌──────────────────────────────────────────────────────────────┐│
│  │              Speech Providers (Plugin Architecture)           ││
│  │  ┌──────────────┐ ┌────────────┐ ┌───────┐ ┌────────────┐  ││
│  │  │Faster-Whisper│ │Win Speech  │ │ Azure │ │OpenAI API  │  ││
│  │  │  (Default)   │ │  (SAPI)    │ │Speech │ │  Whisper   │  ││
│  │  └──────────────┘ └────────────┘ └───────┘ └────────────┘  ││
│  └──────────────────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
┌─────────┐     ┌─────┐     ┌──────────┐     ┌───────────┐     ┌──────┐
│Microphone│────▶│ VAD │────▶│ Provider │────▶│ Clipboard │────▶│Paste │
│  Input   │     │     │     │(Whisper) │     │  (Copy)   │     │(Ctrl+V)
└─────────┘     └─────┘     └──────────┘     └───────────┘     └──────┘
                                  │                                   │
                                  ▼                                   ▼
                            ┌──────────┐                     ┌──────────────┐
                            │ History  │                     │ Active App   │
                            │ (SQLite) │                     │(VS Code, etc)│
                            └──────────┘                     └──────────────┘
```

## Class Diagram (Key Components)

```
ISpeechProvider (interface)
├── FasterWhisperProvider  ← Default, local, private
├── WindowsSpeechProvider  ← Zero-dependency fallback
├── AzureSpeechProvider    ← Cloud, high accuracy
└── OpenAIWhisperProvider  ← Cloud, OpenAI API

IAudioCapture (interface)
└── SoundDeviceCapture     ← sounddevice library

IClipboardService (interface)
└── WindowsClipboardService ← pyperclip with retry

IKeyboardService (interface)
└── WindowsKeyboardService  ← keyboard library

IHistoryRepository (interface)
└── SQLiteHistoryRepository ← SQLite with FTS5

ISettingsRepository (interface)
└── JsonSettingsRepository  ← Human-readable JSON
```

## Dependency Injection

```python
DependencyContainer
├── builds → AppController
│   ├── DictationService
│   │   ├── IAudioCapture → SoundDeviceCapture
│   │   ├── ISpeechProvider → FasterWhisperProvider (or others)
│   │   ├── IClipboardService → WindowsClipboardService
│   │   ├── IKeyboardService → WindowsKeyboardService
│   │   ├── IHistoryRepository → SQLiteHistoryRepository
│   │   └── EventBus (shared)
│   ├── HotkeyService
│   │   └── IKeyboardService → WindowsKeyboardService
│   └── ISettingsRepository → JsonSettingsRepository
```

## Storage Design

### SQLite (History)
```sql
CREATE TABLE transcriptions (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    language TEXT DEFAULT 'en',
    confidence REAL DEFAULT 0.0,
    timestamp TEXT NOT NULL,
    duration_seconds REAL DEFAULT 0.0,
    provider TEXT DEFAULT '',
    segments TEXT DEFAULT '[]',  -- JSON array
    word_count INTEGER DEFAULT 0
);

CREATE INDEX idx_timestamp ON transcriptions(timestamp);
CREATE VIRTUAL TABLE transcriptions_fts USING fts5(text);
```

### JSON (Settings)
```json
{
  "language": "en",
  "dictation_mode": "immediate",
  "auto_paste": true,
  "confidence_threshold": 0.6,
  "hotkeys": {
    "start_listening": "ctrl+alt+s",
    "stop_listening": "ctrl+alt+x"
  },
  "audio": {
    "sample_rate": 16000,
    "silence_duration_ms": 700
  },
  "provider": {
    "active_provider": "faster_whisper",
    "whisper_model_size": "base"
  }
}
```

## Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| Clipboard locked by another app | Retry with backoff (3 attempts) |
| Microphone disconnected mid-session | Error callback → auto-stop → notify user |
| Speech model OOM on large models | Default to "base", validate RAM before loading |
| Paste blocked by target app | Fallback to type_text(), show clipboard-only notification |
| Duplicate paste on fast speech | Minimum paste interval (300ms), dedup check |
| Hotkey conflicts with other apps | Configurable hotkeys, warn on conflict |
| Long silence wastes resources | VAD with adaptive threshold, only transcribe speech |
