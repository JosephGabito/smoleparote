from smoleparote.domain.transcription import TranscriptionResult


class TestTranscriptionResult:
    def test_non_empty_text(self) -> None:
        result = TranscriptionResult(text="hello world")
        assert not result.is_empty
        assert result.text == "hello world"

    def test_empty_text(self) -> None:
        result = TranscriptionResult(text="")
        assert result.is_empty

    def test_whitespace_only_is_empty(self) -> None:
        result = TranscriptionResult(text="   \n\t  ")
        assert result.is_empty

    def test_immutable(self) -> None:
        result = TranscriptionResult(text="hello")
        try:
            result.text = "changed"  # type: ignore[misc]
            assert False, "Should not allow mutation"
        except AttributeError:
            pass
