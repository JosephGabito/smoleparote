import numpy as np

from smoleparote.domain.recording import AudioSegment, RecordingState


class TestAudioSegment:
    def test_duration(self) -> None:
        samples = np.zeros(16000, dtype=np.float32)
        segment = AudioSegment(samples=samples, sample_rate=16000)
        assert segment.duration_seconds == 1.0

    def test_empty_segment(self) -> None:
        segment = AudioSegment(samples=np.array([], dtype=np.float32), sample_rate=16000)
        assert segment.is_empty
        assert segment.duration_seconds == 0.0

    def test_non_empty_segment(self) -> None:
        samples = np.ones(8000, dtype=np.float32)
        segment = AudioSegment(samples=samples, sample_rate=16000)
        assert not segment.is_empty
        assert segment.duration_seconds == 0.5


class TestRecordingState:
    def test_states_exist(self) -> None:
        assert RecordingState.IDLE.value == "idle"
        assert RecordingState.RECORDING.value == "recording"
        assert RecordingState.TRANSCRIBING.value == "transcribing"
        assert RecordingState.DELIVERING.value == "delivering"
