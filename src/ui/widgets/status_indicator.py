"""Status indicator widget."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor, QPainter, QPaintEvent
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel

from src.domain.models.enums import ListeningState


class StatusIndicator(QWidget):
    """Visual status indicator with animated dot."""

    STATE_COLORS = {
        ListeningState.IDLE: "#585b70",
        ListeningState.LISTENING: "#a6e3a1",
        ListeningState.PAUSED: "#f9e2af",
        ListeningState.PROCESSING: "#89b4fa",
        ListeningState.ERROR: "#f38ba8",
    }

    STATE_LABELS = {
        ListeningState.IDLE: "Idle",
        ListeningState.LISTENING: "🎤 Listening...",
        ListeningState.PAUSED: "⏸ Paused",
        ListeningState.PROCESSING: "⚙ Processing...",
        ListeningState.ERROR: "⚠ Error",
    }

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._state = ListeningState.IDLE
        self._pulse = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._dot = _PulseDot(self)
        self._label = QLabel(self.STATE_LABELS[self._state])
        self._label.setStyleSheet("font-size: 14px; font-weight: bold;")

        layout.addWidget(self._dot)
        layout.addWidget(self._label)
        layout.addStretch()

    def set_state(self, state: ListeningState) -> None:
        """Update the status display."""
        self._state = state
        color = self.STATE_COLORS.get(state, "#585b70")
        label = self.STATE_LABELS.get(state, "Unknown")

        self._dot.set_color(color)
        self._dot.set_pulsing(state == ListeningState.LISTENING)
        self._label.setText(label)
        self._label.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {color};")


class _PulseDot(QWidget):
    """Animated pulsing dot."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._color = QColor("#585b70")
        self._opacity = 1.0
        self._pulsing = False
        self.setFixedSize(16, 16)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._direction = -1

    def set_color(self, color: str) -> None:
        self._color = QColor(color)
        self.update()

    def set_pulsing(self, pulsing: bool) -> None:
        self._pulsing = pulsing
        if pulsing:
            self._timer.start(50)
        else:
            self._timer.stop()
            self._opacity = 1.0
            self.update()

    def _animate(self) -> None:
        self._opacity += self._direction * 0.05
        if self._opacity <= 0.3:
            self._direction = 1
        elif self._opacity >= 1.0:
            self._direction = -1
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(self._opacity)
        painter.setBrush(self._color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(2, 2, 12, 12)
        painter.end()
