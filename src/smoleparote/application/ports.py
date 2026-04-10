from typing import Protocol

from smoleparote.domain.recording import AudioSegment
from smoleparote.domain.transcription import TranscriptionResult


class AudioRecorder(Protocol):
    def start(self) -> None: ...
    def stop(self) -> AudioSegment: ...


class Transcriber(Protocol):
    def transcribe(self, audio: AudioSegment) -> TranscriptionResult: ...


class TextOutputter(Protocol):
    def snapshot_focus(self) -> None:
        """Capture the currently focused application.

        Must be called before any UI (overlay) is shown, so that output()
        can restore focus to the correct target after transcription.
        """
        ...

    def output(self, text: str) -> bool:
        """Copy text to clipboard and attempt to paste into the captured target.

        Text is always placed on the clipboard first (the guaranteed path).
        If auto-insert mode is active, restores focus to the captured app
        and simulates Cmd+V.

        Returns True if paste was attempted (does NOT confirm the target
        accepted it — paste success is unverifiable). Returns False if
        text is clipboard-only.
        """
        ...


class UINotifier(Protocol):
    def show_recording(self) -> None: ...
    def show_success(self, message: str, paste_attempted: bool) -> None: ...
    def show_error(self, message: str) -> None: ...
    def hide(self) -> None: ...
