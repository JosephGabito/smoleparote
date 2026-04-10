from dataclasses import dataclass


@dataclass(frozen=True)
class TranscriptionResult:
    """Output of speech-to-text processing."""

    text: str

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()
