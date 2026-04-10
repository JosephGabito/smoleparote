"""Configurable global hotkey listener using pynput.

Behavior: Hold the configured key combination to record, release any to stop.

Default: Right Option (single modifier hold-to-record).
Configurable via settings to any combination of modifiers and/or regular keys.

pynput requires Accessibility permission on macOS
(System Settings > Privacy & Security > Accessibility).
"""

import logging
import threading
from collections.abc import Callable

from pynput import keyboard

logger = logging.getLogger(__name__)

# Maps internal key names to the set of pynput Key constants that match.
# "left_option" matches Key.alt and Key.alt_l (they are aliases on macOS).
_MODIFIER_KEYS: dict[str, tuple[keyboard.Key, ...]] = {
    "right_option": (keyboard.Key.alt_r,),
    "left_option": (keyboard.Key.alt, keyboard.Key.alt_l),
    "option": (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r),
    "right_command": (keyboard.Key.cmd_r,),
    "left_command": (keyboard.Key.cmd, keyboard.Key.cmd_l),
    "command": (keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r),
    "right_shift": (keyboard.Key.shift_r,),
    "left_shift": (keyboard.Key.shift, keyboard.Key.shift_l),
    "shift": (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r),
    "right_control": (keyboard.Key.ctrl_r,),
    "left_control": (keyboard.Key.ctrl, keyboard.Key.ctrl_l),
    "control": (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r),
}

DEFAULT_HOTKEY: tuple[str, ...] = ("right_option",)


def display_name(key_name: str) -> str:
    """Human-readable label for an internal key name."""
    _DISPLAY: dict[str, str] = {
        "right_option": "Right \u2325",
        "left_option": "Left \u2325",
        "option": "\u2325",
        "right_command": "Right \u2318",
        "left_command": "Left \u2318",
        "command": "\u2318",
        "right_shift": "Right \u21e7",
        "left_shift": "Left \u21e7",
        "shift": "\u21e7",
        "right_control": "Right \u2303",
        "left_control": "Left \u2303",
        "control": "\u2303",
    }
    return _DISPLAY.get(key_name, key_name.upper())


class HotkeyListener:
    """Listens for a configurable hold-to-record hotkey."""

    def __init__(
        self,
        keys: tuple[str, ...],
        on_activate: Callable[[], None],
        on_deactivate: Callable[[], None],
    ) -> None:
        self._on_activate = on_activate
        self._on_deactivate = on_deactivate
        self._configured_keys = keys
        self._pressed: dict[str, bool] = {k: False for k in keys}
        self._active = False
        self._lock = threading.Lock()
        self._listener: keyboard.Listener | None = None

    def start(self) -> None:
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.daemon = True
        self._listener.start()
        label = " + ".join(display_name(k) for k in self._configured_keys)
        logger.info("Hotkey listener started (%s hold-to-record)", label)

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None

    def update_keys(self, keys: tuple[str, ...]) -> None:
        """Change the hotkey combination. Takes effect immediately.

        Swaps the key set atomically without restarting the listener thread.
        pynput listeners cannot be safely stopped from a foreign thread on
        macOS (causes SIGTRAP via the event tap API).
        """
        with self._lock:
            self._configured_keys = keys
            self._pressed = {k: False for k in keys}
            self._active = False
        label = " + ".join(display_name(k) for k in keys)
        logger.info("Hotkey updated to %s", label)

    def _key_matches(self, key: keyboard.Key | keyboard.KeyCode | None, name: str) -> bool:
        if name in _MODIFIER_KEYS:
            return key in _MODIFIER_KEYS[name]
        # Regular key (letter/digit)
        if isinstance(key, keyboard.KeyCode) and key.char:
            return key.char.lower() == name.lower()
        return False

    def _on_press(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        with self._lock:
            for name in self._configured_keys:
                if self._key_matches(key, name):
                    self._pressed[name] = True

            if all(self._pressed.values()) and not self._active:
                self._active = True
                logger.debug("Hotkey activated")
                threading.Thread(target=self._on_activate, daemon=True).start()

    def _on_release(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        with self._lock:
            was_active = self._active

            for name in self._configured_keys:
                if self._key_matches(key, name):
                    self._pressed[name] = False

            if was_active and not all(self._pressed.values()):
                self._active = False
                logger.debug("Hotkey deactivated")
                threading.Thread(target=self._on_deactivate, daemon=True).start()
