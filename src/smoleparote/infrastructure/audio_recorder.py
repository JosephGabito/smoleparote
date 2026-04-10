"""Audio recording via sounddevice.

Thread safety: two separate locks prevent races between the PortAudio
callback thread and the main recording lifecycle.

- _stream_lock: guards stream create/start/stop/close
- _buffer_lock: guards _chunks append (callback) and drain (stop)

These are never held simultaneously, so no deadlock is possible.
The PortAudio callback must not block on _stream_lock (which is held
during stream.stop(), which waits for the callback to finish).
"""

import logging
import threading

import numpy as np
import sounddevice as sd

from smoleparote.domain.recording import AudioSegment

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
CHANNELS = 1


class SounddeviceRecorder:
    """Records audio from the default microphone using sounddevice."""

    def __init__(self, sample_rate: int = SAMPLE_RATE) -> None:
        self._sample_rate = sample_rate
        self._chunks: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._stream_lock = threading.Lock()
        self._buffer_lock = threading.Lock()

    def start(self) -> None:
        with self._stream_lock:
            with self._buffer_lock:
                self._chunks = []
            self._stream = sd.InputStream(
                samplerate=self._sample_rate,
                channels=CHANNELS,
                dtype="float32",
                callback=self._audio_callback,
            )
            self._stream.start()
            logger.info("Recording started")

    def stop(self) -> AudioSegment:
        with self._stream_lock:
            if self._stream is not None:
                self._stream.stop()
                self._stream.close()
                self._stream = None

        # Stream is stopped — no more callbacks can fire.
        with self._buffer_lock:
            chunks = self._chunks
            self._chunks = []

        logger.info("Recording stopped, %d chunks captured", len(chunks))

        if not chunks:
            return AudioSegment(
                samples=np.array([], dtype=np.float32),
                sample_rate=self._sample_rate,
            )

        samples = np.concatenate(chunks).flatten()
        return AudioSegment(samples=samples, sample_rate=self._sample_rate)

    def _audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: object,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            logger.warning("Audio callback status: %s", status)
        chunk = indata.copy()
        with self._buffer_lock:
            self._chunks.append(chunk)
