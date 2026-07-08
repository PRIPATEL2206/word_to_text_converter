"""Tests for clipboard service."""
import pytest
from unittest.mock import patch, MagicMock

from src.infrastructure.clipboard.win_clipboard import WindowsClipboardService


class TestWindowsClipboardService:
    """Tests for clipboard operations."""

    @patch("pyperclip.copy")
    def test_copy_text_success(self, mock_copy):
        service = WindowsClipboardService()
        result = service.copy_text("hello world")

        assert result is True
        mock_copy.assert_called_once_with("hello world")

    @patch("pyperclip.copy")
    def test_copy_text_retry_on_failure(self, mock_copy):
        mock_copy.side_effect = [Exception("locked"), None]

        service = WindowsClipboardService(max_retries=3, retry_delay=0.01)
        result = service.copy_text("test")

        assert result is True
        assert mock_copy.call_count == 2

    @patch("pyperclip.copy")
    def test_copy_text_all_retries_fail(self, mock_copy):
        mock_copy.side_effect = Exception("locked")

        service = WindowsClipboardService(max_retries=2, retry_delay=0.01)
        result = service.copy_text("test")

        assert result is False

    @patch("pyperclip.paste")
    def test_get_text(self, mock_paste):
        mock_paste.return_value = "clipboard content"

        service = WindowsClipboardService()
        assert service.get_text() == "clipboard content"

    @patch("pyperclip.paste")
    def test_get_text_empty(self, mock_paste):
        mock_paste.return_value = ""

        service = WindowsClipboardService()
        assert service.get_text() is None

    @patch("pyperclip.paste")
    def test_has_text(self, mock_paste):
        mock_paste.return_value = "some text"

        service = WindowsClipboardService()
        assert service.has_text() is True

    @patch("pyperclip.copy")
    def test_clear(self, mock_copy):
        service = WindowsClipboardService()
        service.clear()
        mock_copy.assert_called_once_with("")
