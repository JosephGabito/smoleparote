"""Dictation use case: record → transcribe → deliver.

Thread safety: start_recording and stop_recording are called from separate
daemon threads spawned by the hotkey listener. A lock guards all state
transitions to prevent races.

Recording timeout: if a recording exceeds _MAX_RECORDING_SECONDS (e.g., a
missed key-up event), the service auto-stops to prevent a stuck state.
"""

import logging
import threading

from smoleparote.application.ports import AudioRecorder, TextOutputter, Transcriber, UINotifier
from smoleparote.domain.recording import RecordingState

logger = logging.getLogger(__name__)

_MAX_RECORDING_SECONDS = 60


class DictationService:
    def __init__(
        self,
        recorder: AudioRecorder,
        transcriber: Transcriber,
        outputter: TextOutputter,
        notifier: UINotifier,
    ) -> None:
        self._recorder = recorder
        self._transcriber = transcriber
        self._outputter = outputter
        self._notifier = notifier
        self._state = RecordingState.IDLE
        self._lock = threading.Lock()
        self._recording_timer: threading.Timer | None = None

    @property
    def state(self) -> RecordingState:
        return self._state

    def _set_state(self, new: RecordingState) -> None:
        with self._lock:
            self._state = new

    # ── Recording ──────────────────────────────────────────

    def start_recording(self) -> None:
        with self._lock:
            if self._state != RecordingState.IDLE:
                return
            self._state = RecordingState.RECORDING

        self._outputter.snapshot_focus()
        self._notifier.show_recording()

        try:
            self._recorder.start()
        except Exception:
            logger.exception("Failed to start recording")
            self._notifier.show_error("Microphone unavailable")
            self._set_state(RecordingState.IDLE)
            return

        self._start_recording_timer()

    def stop_recording(self) -> None:
        with self._lock:
            if self._state != RecordingState.RECORDING:
                return
            self._state = RecordingState.TRANSCRIBING

        self._cancel_recording_timer()

        try:
            self._stop_and_deliver()
        except Exception:
            logger.exception("Unexpected error in dictation pipeline")
            try:
                self._notifier.show_error("Something went wrong")
            except Exception:
                pass
            self._set_state(RecordingState.IDLE)

    # ── Pipeline ───────────────────────────────────────────

    def _stop_and_deliver(self) -> None:
        """Stop recording, transcribe, and deliver. Always returns to IDLE."""
        # 1. Stop recorder
        try:
            audio = self._recorder.stop()
        except Exception:
            logger.exception("Failed to stop recording")
            self._notifier.show_error("Recording failed")
            self._set_state(RecordingState.IDLE)
            return

        if audio.is_empty:
            self._notifier.hide()
            self._set_state(RecordingState.IDLE)
            return

        # 2. Transcribe
        try:
            result = self._transcriber.transcribe(audio)
        except Exception:
            logger.exception("Transcription failed")
            self._notifier.show_error("Transcription failed")
            self._set_state(RecordingState.IDLE)
            return

        if result.is_empty:
            self._notifier.hide()
            self._set_state(RecordingState.IDLE)
            return

        # 3. Deliver
        self._set_state(RecordingState.DELIVERING)
        try:
            paste_attempted = self._outputter.output(result.text)
            preview = result.text[:60]
            self._notifier.show_success(preview, paste_attempted=paste_attempted)
        except Exception:
            logger.exception("Text output failed")
            self._notifier.show_error("Output failed")
        finally:
            self._set_state(RecordingState.IDLE)

    # ── Safety timer ───────────────────────────────────────

    def _start_recording_timer(self) -> None:
        self._recording_timer = threading.Timer(
            _MAX_RECORDING_SECONDS, self._on_recording_timeout
        )
        self._recording_timer.daemon = True
        self._recording_timer.start()

    def _cancel_recording_timer(self) -> None:
        timer = self._recording_timer
        if timer is not None:
            timer.cancel()
            self._recording_timer = None

    def _on_recording_timeout(self) -> None:
        logger.warning("Recording timed out after %ds — auto-stopping", _MAX_RECORDING_SECONDS)
        self.stop_recording()
