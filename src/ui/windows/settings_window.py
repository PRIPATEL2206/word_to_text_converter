"""Settings window for Voice2Cursor."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QPushButton,
    QLabel,
    QComboBox,
    QCheckBox,
    QSlider,
    QLineEdit,
    QTabWidget,
    QWidget,
    QSpinBox,
    QKeySequenceEdit,
    QMessageBox,
)

from src.domain.models.settings import AppSettings, HotkeyConfig, AudioSettings, ProviderSettings

if TYPE_CHECKING:
    from src.domain.interfaces.settings_repository import ISettingsRepository
    from src.infrastructure.audio.sounddevice_capture import SoundDeviceCapture


class SettingsWindow(QDialog):
    """Settings configuration dialog."""

    settings_saved = pyqtSignal(object)  # Emits AppSettings

    def __init__(self, settings: AppSettings, audio_capture=None, parent=None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._audio_capture = audio_capture
        self._setup_ui()
        self._load_values()

    def _setup_ui(self) -> None:
        """Build settings UI."""
        self.setWindowTitle("Voice2Cursor - Settings")
        self.setMinimumSize(550, 500)
        self.resize(600, 550)

        layout = QVBoxLayout(self)

        # Tabs
        tabs = QTabWidget()
        tabs.addTab(self._create_general_tab(), "⚙ General")
        tabs.addTab(self._create_audio_tab(), "🎤 Audio")
        tabs.addTab(self._create_provider_tab(), "🧠 Provider")
        tabs.addTab(self._create_hotkeys_tab(), "⌨ Hotkeys")
        layout.addWidget(tabs)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        reset_btn = QPushButton("Reset Defaults")
        reset_btn.clicked.connect(self._on_reset)
        btn_layout.addWidget(reset_btn)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("Save")
        save_btn.setObjectName("start_btn")
        save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _create_general_tab(self) -> QWidget:
        """General settings tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Dictation group
        dictation_group = QGroupBox("Dictation")
        form = QFormLayout(dictation_group)

        self._mode_combo = QComboBox()
        self._mode_combo.addItems(["Immediate (Auto-Paste)", "Clipboard Only", "Preview & Approve"])
        form.addRow("Default Mode:", self._mode_combo)

        self._language_combo = QComboBox()
        self._language_combo.addItems([
            "English", "Spanish", "French", "German", "Italian",
            "Portuguese", "Chinese", "Japanese", "Korean", "Hindi",
        ])
        form.addRow("Language:", self._language_combo)

        self._confidence_slider = QSlider(Qt.Orientation.Horizontal)
        self._confidence_slider.setRange(0, 100)
        self._confidence_slider.setValue(60)
        self._confidence_label = QLabel("0.60")
        self._confidence_slider.valueChanged.connect(
            lambda v: self._confidence_label.setText(f"{v / 100:.2f}")
        )
        confidence_layout = QHBoxLayout()
        confidence_layout.addWidget(self._confidence_slider)
        confidence_layout.addWidget(self._confidence_label)
        form.addRow("Min Confidence:", confidence_layout)

        layout.addWidget(dictation_group)

        # Behavior group
        behavior_group = QGroupBox("Behavior")
        behavior_form = QFormLayout(behavior_group)

        self._auto_paste_check = QCheckBox("Automatically paste recognized text")
        behavior_form.addRow(self._auto_paste_check)

        self._start_windows_check = QCheckBox("Start with Windows")
        behavior_form.addRow(self._start_windows_check)

        self._minimize_tray_check = QCheckBox("Minimize to system tray")
        behavior_form.addRow(self._minimize_tray_check)

        self._notifications_check = QCheckBox("Show notifications")
        behavior_form.addRow(self._notifications_check)

        layout.addWidget(behavior_group)
        layout.addStretch()
        return widget

    def _create_audio_tab(self) -> QWidget:
        """Audio settings tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Device group
        device_group = QGroupBox("Microphone")
        form = QFormLayout(device_group)

        self._device_combo = QComboBox()
        self._device_combo.addItem("Default System Microphone")
        # Populate with available devices
        if self._audio_capture:
            try:
                devices = self._audio_capture.list_devices()
                for dev in devices:
                    self._device_combo.addItem(f"{dev.name} ({dev.host_api})", dev.id)
            except Exception:
                pass
        form.addRow("Input Device:", self._device_combo)

        self._sample_rate_combo = QComboBox()
        self._sample_rate_combo.addItems(["16000", "22050", "44100", "48000"])
        form.addRow("Sample Rate:", self._sample_rate_combo)

        layout.addWidget(device_group)

        # Detection group
        detection_group = QGroupBox("Voice Detection")
        det_form = QFormLayout(detection_group)

        self._silence_spin = QSpinBox()
        self._silence_spin.setRange(200, 3000)
        self._silence_spin.setSuffix(" ms")
        self._silence_spin.setValue(700)
        det_form.addRow("Silence Timeout:", self._silence_spin)

        self._max_recording_spin = QSpinBox()
        self._max_recording_spin.setRange(10, 600)
        self._max_recording_spin.setSuffix(" sec")
        self._max_recording_spin.setValue(300)
        det_form.addRow("Max Recording:", self._max_recording_spin)

        layout.addWidget(detection_group)
        layout.addStretch()
        return widget

    def _create_provider_tab(self) -> QWidget:
        """Speech provider settings tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Provider selection
        provider_group = QGroupBox("Speech Recognition Provider")
        form = QFormLayout(provider_group)

        self._provider_combo = QComboBox()
        self._provider_combo.addItems([
            "Faster-Whisper (Local - Recommended)",
            "Windows Speech Recognition (Local)",
            "Azure Speech Services (Cloud)",
            "OpenAI Whisper API (Cloud)",
        ])
        self._provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        form.addRow("Provider:", self._provider_combo)

        layout.addWidget(provider_group)

        # Faster Whisper settings
        self._whisper_group = QGroupBox("Faster-Whisper Settings")
        whisper_form = QFormLayout(self._whisper_group)

        self._model_combo = QComboBox()
        self._model_combo.addItems(["tiny", "base", "small", "medium", "large-v2", "large-v3"])
        whisper_form.addRow("Model Size:", self._model_combo)

        self._device_type_combo = QComboBox()
        self._device_type_combo.addItems(["cpu", "cuda"])
        whisper_form.addRow("Device:", self._device_type_combo)

        self._compute_combo = QComboBox()
        self._compute_combo.addItems(["int8", "float16", "float32"])
        whisper_form.addRow("Compute Type:", self._compute_combo)

        layout.addWidget(self._whisper_group)

        # Cloud provider settings
        self._cloud_group = QGroupBox("Cloud Provider Settings")
        cloud_form = QFormLayout(self._cloud_group)

        self._azure_key_edit = QLineEdit()
        self._azure_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._azure_key_edit.setPlaceholderText("Enter Azure Speech key...")
        cloud_form.addRow("Azure Key:", self._azure_key_edit)

        self._azure_region_edit = QLineEdit()
        self._azure_region_edit.setPlaceholderText("e.g., eastus")
        cloud_form.addRow("Azure Region:", self._azure_region_edit)

        self._openai_key_edit = QLineEdit()
        self._openai_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._openai_key_edit.setPlaceholderText("Enter OpenAI API key...")
        cloud_form.addRow("OpenAI Key:", self._openai_key_edit)

        layout.addWidget(self._cloud_group)
        self._cloud_group.hide()

        layout.addStretch()
        return widget

    def _create_hotkeys_tab(self) -> QWidget:
        """Hotkey configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("Global Hotkeys")
        form = QFormLayout(group)

        self._hotkey_start = QLineEdit()
        self._hotkey_start.setPlaceholderText("ctrl+alt+s")
        form.addRow("Start Listening:", self._hotkey_start)

        self._hotkey_stop = QLineEdit()
        self._hotkey_stop.setPlaceholderText("ctrl+alt+x")
        form.addRow("Stop Listening:", self._hotkey_stop)

        self._hotkey_pause = QLineEdit()
        self._hotkey_pause.setPlaceholderText("ctrl+alt+p")
        form.addRow("Pause:", self._hotkey_pause)

        self._hotkey_resume = QLineEdit()
        self._hotkey_resume.setPlaceholderText("ctrl+alt+r")
        form.addRow("Resume:", self._hotkey_resume)

        self._hotkey_toggle = QLineEdit()
        self._hotkey_toggle.setPlaceholderText("ctrl+alt+m")
        form.addRow("Toggle Mode:", self._hotkey_toggle)

        note = QLabel(
            "<i>Format: modifier+modifier+key (e.g., ctrl+alt+s)<br>"
            "Modifiers: ctrl, alt, shift, win</i>"
        )
        note.setStyleSheet("color: #a6adc8; font-size: 11px;")
        form.addRow(note)

        layout.addWidget(group)
        layout.addStretch()
        return widget

    def _load_values(self) -> None:
        """Load current settings into UI."""
        s = self._settings

        # General
        mode_map = {"immediate": 0, "clipboard_only": 1, "preview": 2}
        self._mode_combo.setCurrentIndex(mode_map.get(s.dictation_mode, 0))

        lang_map = {"en": 0, "es": 1, "fr": 2, "de": 3, "it": 4, "pt": 5, "zh": 6, "ja": 7, "ko": 8, "hi": 9}
        self._language_combo.setCurrentIndex(lang_map.get(s.language, 0))

        self._confidence_slider.setValue(int(s.confidence_threshold * 100))
        self._auto_paste_check.setChecked(s.auto_paste)
        self._start_windows_check.setChecked(s.start_with_windows)
        self._minimize_tray_check.setChecked(s.minimize_to_tray)
        self._notifications_check.setChecked(s.show_notifications)

        # Audio
        sr_map = {"16000": 0, "22050": 1, "44100": 2, "48000": 3}
        self._sample_rate_combo.setCurrentIndex(sr_map.get(str(s.audio.sample_rate), 0))
        self._silence_spin.setValue(s.audio.silence_duration_ms)
        self._max_recording_spin.setValue(s.audio.max_recording_seconds)

        # Provider
        provider_map = {"faster_whisper": 0, "windows_speech": 1, "azure_speech": 2, "openai_whisper": 3}
        self._provider_combo.setCurrentIndex(provider_map.get(s.provider.active_provider, 0))

        model_map = {"tiny": 0, "base": 1, "small": 2, "medium": 3, "large-v2": 4, "large-v3": 5}
        self._model_combo.setCurrentIndex(model_map.get(s.provider.whisper_model_size, 1))

        device_map = {"cpu": 0, "cuda": 1}
        self._device_type_combo.setCurrentIndex(device_map.get(s.provider.whisper_device, 0))

        compute_map = {"int8": 0, "float16": 1, "float32": 2}
        self._compute_combo.setCurrentIndex(compute_map.get(s.provider.whisper_compute_type, 0))

        self._azure_key_edit.setText(s.provider.azure_speech_key)
        self._azure_region_edit.setText(s.provider.azure_speech_region)
        self._openai_key_edit.setText(s.provider.openai_api_key)

        # Hotkeys
        self._hotkey_start.setText(s.hotkeys.start_listening)
        self._hotkey_stop.setText(s.hotkeys.stop_listening)
        self._hotkey_pause.setText(s.hotkeys.pause_listening)
        self._hotkey_resume.setText(s.hotkeys.resume_listening)
        self._hotkey_toggle.setText(s.hotkeys.toggle_mode)

    def _on_provider_changed(self, index: int) -> None:
        """Show/hide provider-specific settings."""
        self._whisper_group.setVisible(index == 0)
        self._cloud_group.setVisible(index >= 2)

    def _on_save(self) -> None:
        """Save settings."""
        mode_values = ["immediate", "clipboard_only", "preview"]
        lang_values = ["en", "es", "fr", "de", "it", "pt", "zh", "ja", "ko", "hi"]
        provider_values = ["faster_whisper", "windows_speech", "azure_speech", "openai_whisper"]
        model_values = ["tiny", "base", "small", "medium", "large-v2", "large-v3"]
        device_values = ["cpu", "cuda"]
        compute_values = ["int8", "float16", "float32"]
        sr_values = [16000, 22050, 44100, 48000]

        self._settings.dictation_mode = mode_values[self._mode_combo.currentIndex()]
        self._settings.language = lang_values[self._language_combo.currentIndex()]
        self._settings.confidence_threshold = self._confidence_slider.value() / 100.0
        self._settings.auto_paste = self._auto_paste_check.isChecked()
        self._settings.start_with_windows = self._start_windows_check.isChecked()
        self._settings.minimize_to_tray = self._minimize_tray_check.isChecked()
        self._settings.show_notifications = self._notifications_check.isChecked()

        self._settings.audio.sample_rate = sr_values[self._sample_rate_combo.currentIndex()]
        self._settings.audio.silence_duration_ms = self._silence_spin.value()
        self._settings.audio.max_recording_seconds = self._max_recording_spin.value()

        self._settings.provider.active_provider = provider_values[self._provider_combo.currentIndex()]
        self._settings.provider.whisper_model_size = model_values[self._model_combo.currentIndex()]
        self._settings.provider.whisper_device = device_values[self._device_type_combo.currentIndex()]
        self._settings.provider.whisper_compute_type = compute_values[self._compute_combo.currentIndex()]
        self._settings.provider.azure_speech_key = self._azure_key_edit.text()
        self._settings.provider.azure_speech_region = self._azure_region_edit.text()
        self._settings.provider.openai_api_key = self._openai_key_edit.text()

        self._settings.hotkeys.start_listening = self._hotkey_start.text()
        self._settings.hotkeys.stop_listening = self._hotkey_stop.text()
        self._settings.hotkeys.pause_listening = self._hotkey_pause.text()
        self._settings.hotkeys.resume_listening = self._hotkey_resume.text()
        self._settings.hotkeys.toggle_mode = self._hotkey_toggle.text()

        self.settings_saved.emit(self._settings)
        self.accept()

    def _on_reset(self) -> None:
        """Reset to defaults."""
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Reset all settings to defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._settings = AppSettings()
            self._load_values()
