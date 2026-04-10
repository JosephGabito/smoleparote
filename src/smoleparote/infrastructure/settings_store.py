"""JSON file-based settings persistence.

Settings are stored at ~/Library/Application Support/SmoleParote/settings.json.
Created with defaults on first load if missing.

Writes are atomic: content goes to a temp file first, then os.replace()
moves it into place. This prevents corrupt half-written files if the
process is killed mid-save.
"""

import json
import logging
import os
import pathlib
import tempfile

from smoleparote.application.settings import Settings

logger = logging.getLogger(__name__)

_SETTINGS_DIR = pathlib.Path.home() / "Library" / "Application Support" / "SmoleParote"
_SETTINGS_FILE = _SETTINGS_DIR / "settings.json"


class JsonSettingsStore:
    def __init__(self, path: pathlib.Path = _SETTINGS_FILE) -> None:
        self._path = path

    def load(self) -> Settings:
        if not self._path.exists():
            logger.info("No settings file found, using defaults")
            return Settings()
        try:
            data = json.loads(self._path.read_text())
            return Settings.model_validate(data)
        except Exception:
            logger.warning("Failed to read settings, using defaults", exc_info=True)
            return Settings()

    def save(self, settings: Settings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(settings.model_dump(mode="json"), indent=2) + "\n"

        # Atomic write: temp file → os.replace
        fd = None
        tmp_path = None
        try:
            fd, tmp_path = tempfile.mkstemp(
                dir=self._path.parent, suffix=".tmp", prefix=".settings-"
            )
            os.write(fd, content.encode("utf-8"))
            os.close(fd)
            fd = None
            os.replace(tmp_path, self._path)
            tmp_path = None
            logger.info("Settings saved to %s", self._path)
        except Exception:
            logger.exception("Failed to save settings")
            raise
        finally:
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
            if tmp_path is not None:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
