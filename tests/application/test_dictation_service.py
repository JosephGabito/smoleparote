import threading
import time

import numpy as np

from smoleparote.application.dictation_service import DictationService
from smoleparote.domain.recording import AudioSegment, RecordingState
from smoleparote.domain.transcription import TranscriptionResult


class FakeRecorder:
    def __init__(self, audio: AudioSegment | None = None) -> None:
        self._audio = audio or AudioSegment(
            samples=np.ones(16000, dtype=np.float32), sample_rate=16000
        )
        self.started = False
        self.stopped = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> AudioSegment:
        self.stopped = True
        return self._audio


class FakeTranscriber:
    def __init__(self, result: TranscriptionResult | None = None) -> None:
        self._result = result or TranscriptionResult(text="hello world")

    def transcribe(self, audio: AudioSegment) -> TranscriptionResult:
        return self._result


class FakeOutputter:
    def __init__(self, returns_inserted: bool = True) -> None:
        self._returns_inserted = returns_inserted
        self.last_text: str | None = None
        self.focus_snapshotted = False

    def snapshot_focus(self) -> None:
        self.focus_snapshotted = True

    def output(self, text: str) -> bool:
        self.last_text = text
        return self._returns_inserted


class FakeNotifier:
    def __init__(self) -> None:
        self.recording_shown = False
        self.last_success: tuple[str, bool] | None = None
        self.last_error: str | None = None
        self.hidden = False

    def show_recording(self) -> None:
        self.recording_shown = True

    def show_success(self, message: str, paste_attempted: bool) -> None:
        self.last_success = (message, paste_attempted)

    def show_error(self, message: str) -> None:
        self.last_error = message

    def hide(self) -> None:
        self.hidden = True


class TestDictationService:
    def _make_service(
        self,
        recorder: FakeRecorder | None = None,
        transcriber: FakeTranscriber | None = None,
        outputter: FakeOutputter | None = None,
        notifier: FakeNotifier | None = None,
    ) -> tuple[DictationService, FakeRecorder, FakeTranscriber, FakeOutputter, FakeNotifier]:
        r = recorder or FakeRecorder()
        t = transcriber or FakeTranscriber()
        o = outputter or FakeOutputter()
        n = notifier or FakeNotifier()
        return DictationService(recorder=r, transcriber=t, outputter=o, notifier=n), r, t, o, n

    def test_full_dictation_loop(self) -> None:
        service, recorder, _, outputter, notifier = self._make_service()
        service.start_recording()
        assert recorder.started
        assert notifier.recording_shown
        assert service.state == RecordingState.RECORDING

        service.stop_recording()
        assert recorder.stopped
        assert outputter.last_text == "hello world"
        assert notifier.last_success is not None
        assert notifier.last_success[1] is True
        assert service.state == RecordingState.IDLE

    def test_empty_transcription_hides_overlay(self) -> None:
        transcriber = FakeTranscriber(result=TranscriptionResult(text=""))
        service, _, _, _, notifier = self._make_service(transcriber=transcriber)
        service.start_recording()
        service.stop_recording()
        assert notifier.hidden
        assert notifier.last_success is None

    def test_clipboard_fallback(self) -> None:
        outputter = FakeOutputter(returns_inserted=False)
        service, _, _, _, notifier = self._make_service(outputter=outputter)
        service.start_recording()
        service.stop_recording()
        assert notifier.last_success is not None
        assert notifier.last_success[1] is False

    def test_snapshot_focus_before_overlay(self) -> None:
        """Focus must be captured before overlay is shown, not after."""
        call_order: list[str] = []

        outputter = FakeOutputter()
        original_snapshot = outputter.snapshot_focus
        def tracking_snapshot() -> None:
            call_order.append("snapshot_focus")
            original_snapshot()
        outputter.snapshot_focus = tracking_snapshot  # type: ignore[assignment]

        notifier = FakeNotifier()
        original_show = notifier.show_recording
        def tracking_show() -> None:
            call_order.append("show_recording")
            original_show()
        notifier.show_recording = tracking_show  # type: ignore[assignment]

        service, _, _, _, _ = self._make_service(outputter=outputter, notifier=notifier)
        service.start_recording()

        assert call_order == ["snapshot_focus", "show_recording"]

    def test_does_not_double_start(self) -> None:
        service, recorder, _, _, _ = self._make_service()
        service.start_recording()
        service.start_recording()  # Should be ignored
        assert recorder.started

    def test_stop_without_start_is_noop(self) -> None:
        service, recorder, _, _, _ = self._make_service()
        service.stop_recording()  # Should not raise
        assert not recorder.stopped

    def test_recording_failure_shows_error(self) -> None:
        recorder = FakeRecorder()
        recorder.start = lambda: (_ for _ in ()).throw(RuntimeError("no mic"))  # type: ignore[assignment,return-value]
        service, _, _, _, notifier = self._make_service(recorder=recorder)
        service.start_recording()
        assert notifier.last_error == "Microphone unavailable"
        assert service.state == RecordingState.IDLE

    def test_transcription_failure_shows_error(self) -> None:
        transcriber = FakeTranscriber()
        transcriber.transcribe = lambda a: (_ for _ in ()).throw(RuntimeError("model error"))  # type: ignore[assignment,return-value]
        service, _, _, _, notifier = self._make_service(transcriber=transcriber)
        service.start_recording()
        service.stop_recording()
        assert notifier.last_error == "Transcription failed"
        assert service.state == RecordingState.IDLE

    def test_output_failure_shows_error_and_returns_to_idle(self) -> None:
        outputter = FakeOutputter()
        outputter.output = lambda t: (_ for _ in ()).throw(RuntimeError("paste failed"))  # type: ignore[assignment,return-value]
        service, _, _, _, notifier = self._make_service(outputter=outputter)
        service.start_recording()
        service.stop_recording()
        assert notifier.last_error == "Output failed"
        assert service.state == RecordingState.IDLE

    def test_state_transitions_through_all_phases(self) -> None:
        """Verify the state machine visits every expected state."""
        states_seen: list[str] = []
        service, _, _, _, _ = self._make_service()

        original_set = service._set_state
        def tracking_set(new: RecordingState) -> None:
            states_seen.append(new.value)
            original_set(new)
        service._set_state = tracking_set  # type: ignore[assignment]

        # start_recording sets RECORDING via the lock, not _set_state
        service.start_recording()
        service.stop_recording()

        # stop_recording: RECORDING→TRANSCRIBING (via lock), then DELIVERING, then IDLE
        assert "delivering" in states_seen
        assert "idle" in states_seen
        assert service.state == RecordingState.IDLE


class TestConcurrency:
    def test_concurrent_start_stop_does_not_crash(self) -> None:
        """Rapid start/stop from different threads must not corrupt state."""
        service, _, _, _, _ = TestDictationService()._make_service()
        errors: list[Exception] = []

        def cycle() -> None:
            try:
                for _ in range(20):
                    service.start_recording()
                    service.stop_recording()
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=cycle) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        assert not errors, f"Concurrent errors: {errors}"
        assert service.state == RecordingState.IDLE


class TestRecordingTimeout:
    def test_timeout_stops_recording(self) -> None:
        """Safety timer must auto-stop a stuck recording."""
        import smoleparote.application.dictation_service as mod

        original = mod._MAX_RECORDING_SECONDS
        mod._MAX_RECORDING_SECONDS = 0.2  # 200ms for test speed

        try:
            service, _, _, _, _ = TestDictationService()._make_service()
            service.start_recording()
            assert service.state == RecordingState.RECORDING

            time.sleep(0.5)
            assert service.state == RecordingState.IDLE
        finally:
            mod._MAX_RECORDING_SECONDS = original
