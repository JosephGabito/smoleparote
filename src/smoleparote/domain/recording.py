from dataclasses import dataclass
from enum import Enum

import numpy as np
from numpy.typing import NDArray


class RecordingState(Enum):
    IDLE = "idle"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    DELIVERING = "delivering"


@dataclass(frozen=True)
class AudioSegment:
    """Raw audio captured from the microphone."""

    samples: NDArray[np.float32]
    sample_rate: int

    @property
    def duration_seconds(self) -> float:
        return len(self.samples) / self.sample_rate

    @property
    def is_empty(self) -> bool:
        return len(self.samples) == 0
