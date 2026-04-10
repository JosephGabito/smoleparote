"""Tests for HotkeyListener key matching logic.

These tests exercise the configurable key matching without starting
actual pynput listeners (which require Accessibility permissions).
"""

from unittest.mock import MagicMock

from pynput import keyboard

from smoleparote.infrastructure.hotkey_listener import HotkeyListener, display_name


class TestKeyMatching:
    def _make_listener(self, keys: tuple[str, ...]) -> HotkeyListener:
        return HotkeyListener(
            keys=keys,
            on_activate=MagicMock(),
            on_deactivate=MagicMock(),
        )

    def test_right_option_matches_alt_r(self) -> None:
        listener = self._make_listener(("right_option",))
        assert listener._key_matches(keyboard.Key.alt_r, "right_option")
        assert not listener._key_matches(keyboard.Key.alt_l, "right_option")

    def test_left_option_matches_alt_and_alt_l(self) -> None:
        listener = self._make_listener(("left_option",))
        assert listener._key_matches(keyboard.Key.alt_l, "left_option")
        assert listener._key_matches(keyboard.Key.alt, "left_option")
        assert not listener._key_matches(keyboard.Key.alt_r, "left_option")

    def test_generic_option_matches_all_alts(self) -> None:
        listener = self._make_listener(("option",))
        assert listener._key_matches(keyboard.Key.alt, "option")
        assert listener._key_matches(keyboard.Key.alt_l, "option")
        assert listener._key_matches(keyboard.Key.alt_r, "option")

    def test_command_variants(self) -> None:
        listener = self._make_listener(("right_command",))
        assert listener._key_matches(keyboard.Key.cmd_r, "right_command")
        assert not listener._key_matches(keyboard.Key.cmd_l, "right_command")

    def test_regular_key_matching(self) -> None:
        listener = self._make_listener(("d",))
        key_d = keyboard.KeyCode.from_char("d")
        key_a = keyboard.KeyCode.from_char("a")
        assert listener._key_matches(key_d, "d")
        assert not listener._key_matches(key_a, "d")

    def test_regular_key_case_insensitive(self) -> None:
        listener = self._make_listener(("d",))
        key_D = keyboard.KeyCode.from_char("D")
        assert listener._key_matches(key_D, "d")


class TestActivation:
    """Test the press/release state machine via direct method calls."""

    def test_single_modifier_activation(self) -> None:
        on_activate = MagicMock()
        on_deactivate = MagicMock()
        listener = HotkeyListener(
            keys=("right_option",),
            on_activate=on_activate,
            on_deactivate=on_deactivate,
        )

        listener._on_press(keyboard.Key.alt_r)
        # on_activate is called in a thread; check state instead
        assert listener._active

        listener._on_release(keyboard.Key.alt_r)
        assert not listener._active

    def test_multi_modifier_requires_all_keys(self) -> None:
        listener = HotkeyListener(
            keys=("option", "command"),
            on_activate=MagicMock(),
            on_deactivate=MagicMock(),
        )

        listener._on_press(keyboard.Key.alt_l)
        assert not listener._active  # Only option pressed

        listener._on_press(keyboard.Key.cmd_l)
        assert listener._active  # Both pressed

        listener._on_release(keyboard.Key.alt_l)
        assert not listener._active  # One released

    def test_unrelated_keys_ignored(self) -> None:
        listener = HotkeyListener(
            keys=("right_option",),
            on_activate=MagicMock(),
            on_deactivate=MagicMock(),
        )

        listener._on_press(keyboard.Key.shift)
        assert not listener._active

        listener._on_press(keyboard.Key.cmd)
        assert not listener._active


class TestDisplayName:
    def test_modifier_display(self) -> None:
        assert "\u2325" in display_name("right_option")
        assert "\u2318" in display_name("command")

    def test_regular_key_uppercased(self) -> None:
        assert display_name("d") == "D"
