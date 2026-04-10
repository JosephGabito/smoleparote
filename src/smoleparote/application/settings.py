"""Application settings model and persistence port."""

import logging
from enum import Enum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, field_validator

logger = logging.getLogger(__name__)


class OutputMode(str, Enum):
    AUTO_INSERT = "auto_insert"
    CLIPBOARD_ONLY = "clipboard_only"


AVAILABLE_MODELS: dict[str, str] = {
    "tiny": "~75MB, fastest",
    "base": "~150MB, balanced",
    "small": "~500MB, accurate",
    "medium": "~1.5GB, most accurate",
}

DEFAULT_HOTKEY: tuple[str, ...] = ("right_option",)

MODIFIER_KEYS: frozenset[str] = frozenset({
    "right_option", "left_option", "option",
    "right_command", "left_command", "command",
    "right_shift", "left_shift", "shift",
    "right_control", "left_control", "control",
})

VALID_HOTKEY_KEYS: frozenset[str] = MODIFIER_KEYS | frozenset({
    *(chr(c) for c in range(ord("a"), ord("z") + 1)),
    *(str(d) for d in range(10)),
})


class Settings(BaseModel):
    """Persistent application settings."""

    model_config = ConfigDict(frozen=True)

    hotkey: tuple[str, ...] = DEFAULT_HOTKEY
    output_mode: OutputMode = OutputMode.AUTO_INSERT
    model_size: str = "tiny"
    launch_at_login: bool = False

    @field_validator("hotkey")
    @classmethod
    def validate_hotkey(cls, v: tuple[str, ...]) -> tuple[str, ...]:
        if not v or not all(k in VALID_HOTKEY_KEYS for k in v):
            logger.warning("Invalid hotkey %s, falling back to default", v)
            return DEFAULT_HOTKEY
        # Must include at least one modifier to avoid hijacking normal typing
        if not any(k in MODIFIER_KEYS for k in v):
            logger.warning("Hotkey %s has no modifier, falling back to default", v)
            return DEFAULT_HOTKEY
        return v

    @field_validator("model_size")
    @classmethod
    def validate_model_size(cls, v: str) -> str:
        if v not in AVAILABLE_MODELS:
            logger.warning("Unknown model '%s', falling back to 'tiny'", v)
            return "tiny"
        return v


class SettingsStore(Protocol):
    def load(self) -> Settings: ...
    def save(self, settings: Settings) -> None: ...
