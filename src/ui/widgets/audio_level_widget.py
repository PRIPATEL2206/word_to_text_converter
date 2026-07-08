"""Audio level indicator widget."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPaintEvent
from PyQt6.QtWidgets import QWidget


class AudioLevelWidget(QWidget):
    """Visual audio level indicator (VU meter style)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._level: float = 0.0
        self._peak: float = 0.0
        self._decay_rate: float = 0.02
        self.setMinimumHeight(20)
        self.setMaximumHeight(20)

        # Decay timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._decay)
        self._timer.start(50)

    def set_level(self, level: float) -> None:
        """Set current audio level (0.0 to 1.0)."""
        self._level = min(1.0, max(0.0, level * 10))  # Scale up for visibility
        if self._level > self._peak:
            self._peak = self._level
        self.update()

    def _decay(self) -> None:
        """Decay peak level."""
        if self._peak > self._level:
            self._peak -= self._decay_rate
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Paint the level meter."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        # Background
        painter.setBrush(QColor("#313244"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, w, h, 4, 4)

        # Level bar
        level_width = int(w * self._level)
        if level_width > 0:
            # Gradient from green to yellow to red
            if self._level < 0.6:
                color = QColor("#a6e3a1")
            elif self._level < 0.85:
                color = QColor("#f9e2af")
            else:
                color = QColor("#f38ba8")

            painter.setBrush(color)
            painter.drawRoundedRect(0, 0, level_width, h, 4, 4)

        # Peak indicator
        peak_x = int(w * self._peak) - 2
        if peak_x > 0:
            painter.setBrush(QColor("#cdd6f4"))
            painter.drawRect(peak_x, 0, 2, h)

        painter.end()
