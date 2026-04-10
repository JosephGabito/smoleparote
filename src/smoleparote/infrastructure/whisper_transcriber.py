"""Local speech-to-text using faster-whisper.

Model choice: 'tiny' (~75MB, <1s for short clips on Apple Silicon CPU).
faster-whisper uses CTranslate2 for inference — no cloud, no GPU required.

Thread safety: a lock serializes load, reload, and transcribe. This prevents
concurrent model loads and ensures a reload completes before the next
transcription uses the new model.
"""

import logging
import threading

from smoleparote.domain.recording import AudioSegment
from smoleparote.domain.transcription import TranscriptionResult

logger = logging.getLogger(__name__)

DEFAULT_MODEL_SIZE = "tiny"


class WhisperTranscriber:
    """Transcribes audio segments using a local Whisper model."""

    def __init__(self, model_size: str = DEFAULT_MODEL_SIZE) -> None:
        self._model_size = model_size
        self._model: object | None = None
        self._lock = threading.Lock()

    @property
    def model_size(self) -> str:
        return self._model_size

    @property
    def model_loaded(self) -> bool:
        return self._model is not None

    def load_model(self) -> None:
        """Pre-load the model. Called at startup to avoid first-transcription delay."""
        with self._lock:
            self._load_unlocked()

    def _load_unlocked(self) -> None:
        """Load the model. Must be called with self._lock held."""
        logger.info("Loading whisper model '%s'...", self._model_size)
        try:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self._model_size, device="cpu", compute_type="int8")
            logger.info("Whisper model '%s' loaded", self._model_size)
        except Exception:
            logger.exception("Failed to load whisper model '%s'", self._model_size)
            self._model = None

    def reload_model(self, model_size: str) -> None:
        """Switch to a different model size. Blocks while loading.

        Waits for any in-progress transcription to finish before swapping.
        """
        with self._lock:
            if model_size == self._model_size and self._model is not None:
                return
            self._model_size = model_size
            self._model = None
            self._load_unlocked()

    def transcribe(self, audio: AudioSegment) -> TranscriptionResult:
        with self._lock:
            if self._model is None:
                self._load_unlocked()
            if self._model is None:
                raise RuntimeError(
                    f"Whisper model '{self._model_size}' is not loaded. "
                    "Check logs for download or memory errors."
                )

            segments, _info = self._model.transcribe(  # type: ignore[union-attr]
                audio.samples,
                beam_size=1,
                language="en",
                vad_filter=True,
            )
            text = " ".join(segment.text.strip() for segment in segments)

        logger.info("Transcribed: %s", text[:80])
        return TranscriptionResult(text=text)
