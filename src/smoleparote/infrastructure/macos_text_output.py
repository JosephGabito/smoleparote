"""macOS text output via clipboard, focus restore, and CGEvent paste.

Strategy:
1. On hotkey press, snapshot the frontmost application (before the overlay appears).
2. On transcription complete, copy text to clipboard.
3. Re-activate the captured application so it regains focus.
4. Simulate Cmd+V to paste into whatever field was active.

Text preservation guarantee:
- Primary: pbcopy to system clipboard.
- Fallback: NSPasteboard if pbcopy fails.
- Emergency: write to ~/Library/Application Support/SmoleParote/last_transcription.txt
  if all clipboard methods fail.

Requires: Accessibility permission (System Settings > Privacy > Accessibility).
"""

import logging
import pathlib
import subprocess
import time
from typing import Any

logger = logging.getLogger(__name__)

_RECOVERY_FILE = (
    pathlib.Path.home() / "Library" / "Application Support" / "SmoleParote" / "last_transcription.txt"
)


def _get_frontmost_app() -> Any | None:
    """Return the NSRunningApplication for the current frontmost app."""
    try:
        import AppKit  # type: ignore[import-untyped]

        return AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    except Exception:
        logger.debug("Failed to capture frontmost app", exc_info=True)
        return None


def _activate_app(app: Any) -> bool:
    """Re-activate a previously captured NSRunningApplication."""
    try:
        import AppKit  # type: ignore[import-untyped]

        return bool(
            app.activateWithOptions_(AppKit.NSApplicationActivateIgnoringOtherApps)
        )
    except Exception:
        logger.debug("Failed to activate app", exc_info=True)
        return False


def _simulate_paste() -> None:
    """Simulate Cmd+V via CGEvents."""
    try:
        from Quartz import (  # type: ignore[import-untyped]
            CGEventCreateKeyboardEvent,
            CGEventPost,
            CGEventSetFlags,
            kCGEventFlagMaskCommand,
            kCGHIDEventTap,
        )

        # Key code 9 = 'v'
        down = CGEventCreateKeyboardEvent(None, 9, True)
        CGEventSetFlags(down, kCGEventFlagMaskCommand)
        up = CGEventCreateKeyboardEvent(None, 9, False)
        CGEventSetFlags(up, kCGEventFlagMaskCommand)
        CGEventPost(kCGHIDEventTap, down)
        CGEventPost(kCGHIDEventTap, up)
    except Exception:
        logger.exception("CGEvent paste simulation failed")


def _copy_to_clipboard(text: str) -> bool:
    """Copy text to the system clipboard. Returns True on success.

    Tries pbcopy first, falls back to NSPasteboard, then emergency file save.
    """
    # Primary: pbcopy
    try:
        subprocess.run(
            ["pbcopy"], input=text.encode("utf-8"), check=True, timeout=5
        )
        return True
    except Exception:
        logger.warning("pbcopy failed, trying NSPasteboard", exc_info=True)

    # Fallback: NSPasteboard
    try:
        import AppKit  # type: ignore[import-untyped]

        pb = AppKit.NSPasteboard.generalPasteboard()
        pb.clearContents()
        pb.setString_forType_(text, AppKit.NSPasteboardTypeString)
        return True
    except Exception:
        logger.exception("NSPasteboard failed")

    # Emergency: file save
    logger.error("All clipboard methods failed — saving text to recovery file")
    logger.error("Lost text: %s", text)
    _emergency_save(text)
    return False


def _emergency_save(text: str) -> None:
    """Last resort: persist text to a file so the user can retrieve it."""
    try:
        _RECOVERY_FILE.parent.mkdir(parents=True, exist_ok=True)
        _RECOVERY_FILE.write_text(text, encoding="utf-8")
        logger.info("Text saved to %s", _RECOVERY_FILE)
    except Exception:
        logger.exception("Emergency file save also failed")


class MacOSTextOutputter:
    """Outputs transcribed text on macOS via clipboard + Cmd+V paste."""

    def __init__(self, clipboard_only: bool = False) -> None:
        self._captured_app: Any | None = None
        self._clipboard_only = clipboard_only

    @property
    def clipboard_only(self) -> bool:
        return self._clipboard_only

    @clipboard_only.setter
    def clipboard_only(self, value: bool) -> None:
        self._clipboard_only = value

    def snapshot_focus(self) -> None:
        """Capture the frontmost app before the overlay steals focus."""
        self._captured_app = _get_frontmost_app()
        if self._captured_app is not None:
            logger.debug("Captured focus: %s", self._captured_app.localizedName())
        else:
            logger.debug("No frontmost app captured")

    def output(self, text: str) -> bool:
        """Copy text to clipboard, restore focus, and paste.

        Returns True if focus was restored and paste attempted,
        False if clipboard-only (no app to restore to, or clipboard_only mode).
        Text is always preserved — either on clipboard, or in recovery file.
        """
        if not _copy_to_clipboard(text):
            return False

        if self._clipboard_only:
            logger.info("Clipboard-only mode — text copied")
            self._captured_app = None
            return False

        captured = self._captured_app
        self._captured_app = None

        if captured is None:
            logger.info("No captured app — text on clipboard only")
            return False

        if not _activate_app(captured):
            logger.info("Could not reactivate app — text on clipboard only")
            return False

        # Brief delay for the target app to regain focus before pasting
        time.sleep(0.08)
        _simulate_paste()
        logger.info("Pasted into %s", captured.localizedName())
        return True
