from smoleparote.application.settings import (
    AVAILABLE_MODELS,
    DEFAULT_HOTKEY,
    MODIFIER_KEYS,
    VALID_HOTKEY_KEYS,
    OutputMode,
    Settings,
)


class TestSettings:
    def test_defaults(self) -> None:
        s = Settings()
        assert s.hotkey == ("right_option",)
        assert s.output_mode == OutputMode.AUTO_INSERT
        assert s.model_size == "tiny"
        assert s.launch_at_login is False

    def test_immutable(self) -> None:
        s = Settings()
        try:
            s.model_size = "base"  # type: ignore[misc]
            assert False, "Should not allow mutation"
        except Exception:
            pass

    def test_custom_values(self) -> None:
        s = Settings(
            hotkey=("option", "command"),
            output_mode=OutputMode.CLIPBOARD_ONLY,
            model_size="base",
            launch_at_login=True,
        )
        assert s.hotkey == ("option", "command")
        assert s.output_mode == OutputMode.CLIPBOARD_ONLY
        assert s.model_size == "base"
        assert s.launch_at_login is True

    def test_serialization_roundtrip(self) -> None:
        s = Settings(hotkey=("right_option",), model_size="small")
        data = s.model_dump(mode="json")
        restored = Settings.model_validate(data)
        assert restored == s

    def test_output_mode_values(self) -> None:
        assert OutputMode.AUTO_INSERT.value == "auto_insert"
        assert OutputMode.CLIPBOARD_ONLY.value == "clipboard_only"

    def test_available_models_has_expected_keys(self) -> None:
        assert "tiny" in AVAILABLE_MODELS
        assert "base" in AVAILABLE_MODELS
        assert "small" in AVAILABLE_MODELS
        assert "medium" in AVAILABLE_MODELS


class TestHotkeyValidation:
    def test_empty_hotkey_recovers_to_default(self) -> None:
        s = Settings(hotkey=())
        assert s.hotkey == DEFAULT_HOTKEY

    def test_invalid_key_name_recovers_to_default(self) -> None:
        s = Settings(hotkey=("not_a_real_key",))
        assert s.hotkey == DEFAULT_HOTKEY

    def test_mixed_valid_invalid_recovers_to_default(self) -> None:
        s = Settings(hotkey=("command", "BOGUS"))
        assert s.hotkey == DEFAULT_HOTKEY

    def test_valid_single_modifier(self) -> None:
        s = Settings(hotkey=("right_option",))
        assert s.hotkey == ("right_option",)

    def test_valid_multi_modifier(self) -> None:
        s = Settings(hotkey=("command", "shift"))
        assert s.hotkey == ("command", "shift")

    def test_valid_modifier_plus_letter(self) -> None:
        s = Settings(hotkey=("command", "d"))
        assert s.hotkey == ("command", "d")

    def test_valid_key_names_contains_modifiers(self) -> None:
        for name in ["right_option", "left_command", "shift", "control"]:
            assert name in VALID_HOTKEY_KEYS

    def test_valid_key_names_contains_letters(self) -> None:
        for c in "abcdefghijklmnopqrstuvwxyz":
            assert c in VALID_HOTKEY_KEYS

    def test_bare_letter_rejected(self) -> None:
        """A hotkey with only regular keys would hijack normal typing."""
        s = Settings(hotkey=("d",))
        assert s.hotkey == DEFAULT_HOTKEY

    def test_bare_digit_rejected(self) -> None:
        s = Settings(hotkey=("1",))
        assert s.hotkey == DEFAULT_HOTKEY

    def test_bare_letters_combo_rejected(self) -> None:
        s = Settings(hotkey=("a", "b"))
        assert s.hotkey == DEFAULT_HOTKEY

    def test_modifier_plus_letter_accepted(self) -> None:
        s = Settings(hotkey=("command", "d"))
        assert s.hotkey == ("command", "d")

    def test_modifier_keys_constant_matches_validator(self) -> None:
        """All modifier keys should be valid hotkey keys."""
        assert MODIFIER_KEYS.issubset(VALID_HOTKEY_KEYS)


class TestModelSizeValidation:
    def test_unknown_model_recovers_to_tiny(self) -> None:
        s = Settings(model_size="gigantic")
        assert s.model_size == "tiny"

    def test_empty_model_recovers_to_tiny(self) -> None:
        s = Settings(model_size="")
        assert s.model_size == "tiny"

    def test_valid_models_accepted(self) -> None:
        for model in AVAILABLE_MODELS:
            s = Settings(model_size=model)
            assert s.model_size == model
