"""Main application window."""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QCloseEvent, QAction
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QTextEdit,
    QTabWidget,
    QSystemTrayIcon,
    QMenu,
    QComboBox,
    QApplication,
)

from src.domain.events.event_bus import Event, EventBus, Events
from src.domain.models.enums import DictationMode, ListeningState
from src.ui.styles.theme import DARK_THEME
from src.ui.widgets.audio_level_widget import AudioLevelWidget
from src.ui.widgets.status_indicator import StatusIndicator

if TYPE_CHECKING:
    from src.application.services.app_controller import AppController


class MainWindow(QMainWindow):
    """Main application window with system tray support."""

    # Qt signals for thread-safe UI updates
    state_changed = pyqtSignal(object)
    text_received = pyqtSignal(str)
    audio_level_changed = pyqtSignal(float)

    def __init__(self, controller: "AppController", event_bus: EventBus) -> None:
        super().__init__()
        self._controller = controller
        self._event_bus = event_bus

        self._setup_window()
        self._setup_ui()
        self._setup_tray()
        self._setup_signals()
        self._subscribe_events()

    def _setup_window(self) -> None:
        """Configure window properties."""
        self.setWindowTitle("Voice2Cursor")
        self.setMinimumSize(600, 500)
        self.resize(700, 550)
        self.setStyleSheet(DARK_THEME)

    def _setup_ui(self) -> None:
        """Build the main UI layout."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QHBoxLayout()
        title = QLabel("🎤 Voice2Cursor")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch()

        # Mode selector
        self._mode_combo = QComboBox()
        self._mode_combo.addItems(["Immediate (Paste)", "Clipboard Only", "Preview"])
        self._mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        header.addWidget(QLabel("Mode:"))
        header.addWidget(self._mode_combo)
        layout.addLayout(header)

        # Status section
        self._status = StatusIndicator()
        layout.addWidget(self._status)

        # Audio level
        self._audio_level = AudioLevelWidget()
        layout.addWidget(self._audio_level)

        # Control buttons
        btn_layout = QHBoxLayout()

        self._start_btn = QPushButton("▶ Start (Ctrl+Alt+S)")
        self._start_btn.setObjectName("start_btn")
        self._start_btn.clicked.connect(self._on_start)

        self._pause_btn = QPushButton("⏸ Pause (Ctrl+Alt+P)")
        self._pause_btn.setObjectName("pause_btn")
        self._pause_btn.clicked.connect(self._on_pause)
        self._pause_btn.setEnabled(False)

        self._stop_btn = QPushButton("⏹ Stop (Ctrl+Alt+X)")
        self._stop_btn.setObjectName("stop_btn")
        self._stop_btn.clicked.connect(self._on_stop)
        self._stop_btn.setEnabled(False)

        btn_layout.addWidget(self._start_btn)
        btn_layout.addWidget(self._pause_btn)
        btn_layout.addWidget(self._stop_btn)
        layout.addLayout(btn_layout)

        # Tab widget
        tabs = QTabWidget()

        # Live text tab
        live_tab = QWidget()
        live_layout = QVBoxLayout(live_tab)
        live_layout.addWidget(QLabel("Last Recognized Text:"))
        self._text_display = QTextEdit()
        self._text_display.setReadOnly(True)
        self._text_display.setPlaceholderText(
            "Recognized speech will appear here...\n\n"
            "Press Ctrl+Alt+S or click Start to begin listening."
        )
        live_layout.addWidget(self._text_display)
        tabs.addTab(live_tab, "🎙 Live")

        # History tab
        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)
        history_layout.addWidget(QLabel("Transcription History:"))
        self._history_display = QTextEdit()
        self._history_display.setReadOnly(True)
        self._history_display.setPlaceholderText("History will appear here...")
        history_layout.addWidget(self._history_display)
        tabs.addTab(history_tab, "📋 History")

        # Info tab
        info_tab = QWidget()
        info_layout = QVBoxLayout(info_tab)
        info_text = QLabel(
            "<h3>Voice2Cursor - Hotkeys</h3>"
            "<table cellpadding='4'>"
            "<tr><td><b>Ctrl+Alt+S</b></td><td>Start listening</td></tr>"
            "<tr><td><b>Ctrl+Alt+X</b></td><td>Stop listening</td></tr>"
            "<tr><td><b>Ctrl+Alt+P</b></td><td>Pause</td></tr>"
            "<tr><td><b>Ctrl+Alt+R</b></td><td>Resume</td></tr>"
            "<tr><td><b>Ctrl+Alt+M</b></td><td>Toggle mode</td></tr>"
            "</table>"
            "<br><p>Speech is captured, transcribed locally using Faster-Whisper, "
            "and automatically pasted at your cursor position.</p>"
        )
        info_text.setTextFormat(Qt.TextFormat.RichText)
        info_text.setWordWrap(True)
        info_layout.addWidget(info_text)
        info_layout.addStretch()
        tabs.addTab(info_tab, "ℹ Info")

        layout.addWidget(tabs)

        # Status bar
        self._statusbar_label = QLabel("Ready | Mode: Immediate")
        self.statusBar().addPermanentWidget(self._statusbar_label)

    def _setup_tray(self) -> None:
        """Setup system tray icon and menu."""
        self._tray = QSystemTrayIcon(self)
        # Use a default icon - in production this would be a custom .ico
        self._tray.setIcon(self.style().standardIcon(
            self.style().StandardPixmap.SP_MediaVolume
        ))
        self._tray.setToolTip("Voice2Cursor - Idle")

        # Tray menu
        tray_menu = QMenu()

        self._tray_status_action = QAction("Status: Idle", self)
        self._tray_status_action.setEnabled(False)
        tray_menu.addAction(self._tray_status_action)
        tray_menu.addSeparator()

        start_action = QAction("Start Listening", self)
        start_action.triggered.connect(self._on_start)
        tray_menu.addAction(start_action)

        stop_action = QAction("Stop Listening", self)
        stop_action.triggered.connect(self._on_stop)
        tray_menu.addAction(stop_action)

        tray_menu.addSeparator()

        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)

        quit_action = QAction("Exit", self)
        quit_action.triggered.connect(self._on_quit)
        tray_menu.addAction(quit_action)

        self._tray.setContextMenu(tray_menu)
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()

    def _setup_signals(self) -> None:
        """Connect Qt signals for thread-safe updates."""
        self.state_changed.connect(self._update_state_ui)
        self.text_received.connect(self._update_text_display)
        self.audio_level_changed.connect(self._audio_level.set_level)

    def _subscribe_events(self) -> None:
        """Subscribe to application events."""
        self._event_bus.subscribe(Events.LISTENING_STARTED, self._on_event_state_change)
        self._event_bus.subscribe(Events.LISTENING_STOPPED, self._on_event_state_change)
        self._event_bus.subscribe(Events.LISTENING_PAUSED, self._on_event_state_change)
        self._event_bus.subscribe(Events.LISTENING_RESUMED, self._on_event_state_change)
        self._event_bus.subscribe(Events.TRANSCRIPTION_COMPLETE, self._on_transcription_event)
        self._event_bus.subscribe(Events.AUDIO_LEVEL_UPDATE, self._on_audio_level_event)

    # Event handlers (called from background threads)
    def _on_event_state_change(self, event: Event) -> None:
        state = self._controller.dictation_state
        self.state_changed.emit(state)

    def _on_transcription_event(self, event: Event) -> None:
        text = event.data.get("text", "")
        if text:
            self.text_received.emit(text)

    def _on_audio_level_event(self, event: Event) -> None:
        level = event.data.get("level", 0.0)
        self.audio_level_changed.emit(level)

    # UI update slots (run on Qt main thread)
    def _update_state_ui(self, state: ListeningState) -> None:
        """Update UI elements based on state."""
        self._status.set_state(state)

        is_active = state in (ListeningState.LISTENING, ListeningState.PAUSED, ListeningState.PROCESSING)
        self._start_btn.setEnabled(not is_active)
        self._stop_btn.setEnabled(is_active)
        self._pause_btn.setEnabled(state == ListeningState.LISTENING)

        if state == ListeningState.PAUSED:
            self._pause_btn.setText("▶ Resume (Ctrl+Alt+R)")
            self._pause_btn.clicked.disconnect()
            self._pause_btn.clicked.connect(self._on_resume)
        else:
            self._pause_btn.setText("⏸ Pause (Ctrl+Alt+P)")
            try:
                self._pause_btn.clicked.disconnect()
            except TypeError:
                pass
            self._pause_btn.clicked.connect(self._on_pause)

        # Update tray
        state_text = state.name.capitalize()
        self._tray.setToolTip(f"Voice2Cursor - {state_text}")
        self._tray_status_action.setText(f"Status: {state_text}")

        # Status bar
        mode_name = self._controller.dictation_mode.name.replace("_", " ").title()
        self._statusbar_label.setText(f"{state_text} | Mode: {mode_name}")

    def _update_text_display(self, text: str) -> None:
        """Update the text display with new transcription."""
        self._text_display.append(f"▸ {text}\n")
        # Auto-scroll
        scrollbar = self._text_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

        # Also add to history
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._history_display.append(f"[{timestamp}] {text}")

    # Button handlers
    def _on_start(self) -> None:
        self._controller.start_listening()

    def _on_stop(self) -> None:
        self._controller.stop_listening()

    def _on_pause(self) -> None:
        self._controller.pause_listening()

    def _on_resume(self) -> None:
        self._controller.resume_listening()

    def _on_mode_changed(self, index: int) -> None:
        modes = [DictationMode.IMMEDIATE, DictationMode.CLIPBOARD_ONLY, DictationMode.PREVIEW]
        if 0 <= index < len(modes):
            self._controller._dictation.set_mode(modes[index])

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show()
            self.activateWindow()

    def _on_quit(self) -> None:
        """Clean exit."""
        self._tray.hide()
        QApplication.quit()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Minimize to tray instead of closing."""
        event.ignore()
        self.hide()
        self._tray.showMessage(
            "Voice2Cursor",
            "Running in background. Double-click tray icon to restore.",
            QSystemTrayIcon.MessageIcon.Information,
            2000,
        )
