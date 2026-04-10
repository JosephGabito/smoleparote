"""Tests for MacOSTextOutputter with mocked pyobjc calls.

These tests verify the focus-capture → clipboard → restore → paste flow
without requiring actual macOS Accessibility permissions.
"""

from unittest.mock import MagicMock, patch

from smoleparote.infrastructure.macos_text_output import MacOSTextOutputter


class TestSnapshotFocus:
    @patch("smoleparote.infrastructure.macos_text_output._get_frontmost_app")
    def test_captures_frontmost_app(self, mock_get: MagicMock) -> None:
        mock_app = MagicMock()
        mock_app.localizedName.return_value = "Safari"
        mock_get.return_value = mock_app

        outputter = MacOSTextOutputter()
        outputter.snapshot_focus()

        mock_get.assert_called_once()
        assert outputter._captured_app is mock_app

    @patch("smoleparote.infrastructure.macos_text_output._get_frontmost_app")
    def test_handles_no_frontmost_app(self, mock_get: MagicMock) -> None:
        mock_get.return_value = None

        outputter = MacOSTextOutputter()
        outputter.snapshot_focus()

        assert outputter._captured_app is None


class TestOutput:
    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_restores_focus_and_pastes(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        mock_copy.return_value = True
        mock_activate.return_value = True
        mock_app = MagicMock()

        outputter = MacOSTextOutputter()
        outputter._captured_app = mock_app

        result = outputter.output("hello world")

        mock_copy.assert_called_once_with("hello world")
        mock_activate.assert_called_once_with(mock_app)
        mock_paste.assert_called_once()
        assert result is True

    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_clipboard_only_when_no_captured_app(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        mock_copy.return_value = True
        outputter = MacOSTextOutputter()
        outputter._captured_app = None

        result = outputter.output("hello world")

        mock_copy.assert_called_once_with("hello world")
        mock_activate.assert_not_called()
        mock_paste.assert_not_called()
        assert result is False

    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_clipboard_only_when_activation_fails(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        mock_copy.return_value = True
        mock_activate.return_value = False
        mock_app = MagicMock()

        outputter = MacOSTextOutputter()
        outputter._captured_app = mock_app

        result = outputter.output("hello world")

        mock_copy.assert_called_once_with("hello world")
        mock_activate.assert_called_once_with(mock_app)
        mock_paste.assert_not_called()
        assert result is False

    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_clears_captured_app_after_successful_paste(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        mock_copy.return_value = True
        mock_activate.return_value = True

        outputter = MacOSTextOutputter()
        outputter._captured_app = MagicMock()

        outputter.output("hello")

        assert outputter._captured_app is None

    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_always_copies_to_clipboard_even_on_paste(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        """Clipboard must be set before paste, not after — it IS the paste source."""
        call_order: list[str] = []
        mock_copy.return_value = True
        mock_activate.return_value = True
        mock_copy.side_effect = lambda t: (call_order.append("copy"), True)[1]
        mock_activate.side_effect = lambda a: (call_order.append("activate"), True)[1]
        mock_paste.side_effect = lambda: call_order.append("paste")

        outputter = MacOSTextOutputter()
        outputter._captured_app = MagicMock()

        outputter.output("hello")

        assert call_order == ["copy", "activate", "paste"]

    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_clipboard_failure_returns_false(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        """If clipboard fails entirely, output returns False and does not paste."""
        mock_copy.return_value = False

        outputter = MacOSTextOutputter()
        outputter._captured_app = MagicMock()

        result = outputter.output("hello")

        assert result is False
        mock_activate.assert_not_called()
        mock_paste.assert_not_called()

    @patch("smoleparote.infrastructure.macos_text_output._simulate_paste")
    @patch("smoleparote.infrastructure.macos_text_output._activate_app")
    @patch("smoleparote.infrastructure.macos_text_output._copy_to_clipboard")
    def test_clipboard_only_mode_skips_paste(
        self, mock_copy: MagicMock, mock_activate: MagicMock, mock_paste: MagicMock
    ) -> None:
        mock_copy.return_value = True

        outputter = MacOSTextOutputter(clipboard_only=True)
        outputter._captured_app = MagicMock()

        result = outputter.output("hello")

        assert result is False
        mock_activate.assert_not_called()
        mock_paste.assert_not_called()
        assert outputter._captured_app is None  # Cleaned up
