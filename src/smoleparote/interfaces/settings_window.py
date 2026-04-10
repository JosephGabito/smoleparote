"""Settings window backed by pywebview with a JS API bridge.

The API object is exposed to the React settings page via window.pywebview.api.
All methods return plain dicts/lists for JSON serialization.
"""

import logging
import pathlib

import webview  # type: ignore[import-untyped]

from smoleparote.application.settings import AVAILABLE_MODELS, OutputMode, Settings
from smoleparote.infrastructure import launch_agent, permissions
from smoleparote.infrastructure.hotkey_listener import HotkeyListener
from smoleparote.infrastructure.macos_text_output import MacOSTextOutputter
from smoleparote.infrastructure.settings_store import JsonSettingsStore
from smoleparote.infrastructure.whisper_transcriber import WhisperTranscriber

logger = logging.getLogger(__name__)

from smoleparote import get_resource_path

FRONTEND_DIST = get_resource_path() / "frontend" / "dist"

FALLBACK_SETTINGS_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
  body { font-family: -apple-system, sans-serif; padding: 24px; color-scheme: light dark; }
  h2 { font-size: 16px; margin: 0 0 16px; }
  p { font-size: 13px; color: #888; }
</style>
</head>
<body>
  <h2>SmoleParote Settings</h2>
  <p>Frontend not built. Run <code>cd frontend && npm run build</code> to enable the settings UI.</p>
</body>
</html>
"""


class SettingsAPI:
    """Python API exposed to the settings React page via pywebview."""

    def __init__(
        self,
        store: JsonSettingsStore,
        hotkey_listener: HotkeyListener,
        transcriber: WhisperTranscriber,
        outputter: MacOSTextOutputter,
    ) -> None:
        self._store = store
        self._hotkey = hotkey_listener
        self._transcriber = transcriber
        self._outputter = outputter

    def get_settings(self) -> dict:
        settings = self._store.load()
        return settings.model_dump(mode="json")

    def get_available_models(self) -> dict:
        return AVAILABLE_MODELS

    def save_settings(self, data: dict) -> dict:
        current = self._store.load()
        updated = Settings.model_validate(data)

        # Apply hotkey change
        if updated.hotkey != current.hotkey:
            self._hotkey.update_keys(updated.hotkey)
            logger.info("Hotkey updated to %s", updated.hotkey)

        # Apply output mode
        self._outputter.clipboard_only = updated.output_mode == OutputMode.CLIPBOARD_ONLY

        # Apply model change — synchronous so we can verify before persisting.
        # Blocks the settings API thread (not the main thread) for a few seconds.
        if updated.model_size != current.model_size:
            logger.info("Reloading model to '%s'...", updated.model_size)
            self._transcriber.reload_model(updated.model_size)
            if not self._transcriber.model_loaded:
                logger.error(
                    "Model '%s' failed to load, reverting to '%s'",
                    updated.model_size, current.model_size,
                )
                self._transcriber.reload_model(current.model_size)
                updated = updated.model_copy(update={"model_size": current.model_size})

        # Apply launch at login — verify it worked before persisting
        if updated.launch_at_login != current.launch_at_login:
            try:
                if updated.launch_at_login:
                    launch_agent.enable()
                else:
                    launch_agent.disable()
            except Exception:
                logger.exception("Launch agent operation failed, reverting setting")
                updated = updated.model_copy(update={"launch_at_login": current.launch_at_login})

        # Persist only after side effects succeed
        self._store.save(updated)
        return updated.model_dump(mode="json")

    def check_permissions(self) -> dict:
        return {
            "microphone": permissions.check_microphone_permission(),
            "accessibility": permissions.check_accessibility_permission(),
            "input_monitoring": permissions.check_input_monitoring_permission(),
        }

    def open_accessibility_settings(self) -> None:
        permissions.open_accessibility_settings()

    def open_microphone_settings(self) -> None:
        permissions.open_microphone_settings()

    def open_input_monitoring_settings(self) -> None:
        permissions.open_input_monitoring_settings()


class SettingsWindow:
    """Manages the settings pywebview window."""

    def __init__(self, api: SettingsAPI) -> None:
        self._api = api
        self._window: webview.Window | None = None

    def create_window(self) -> webview.Window:
        """Create the settings window (hidden). Call before webview.start()."""
        settings_path = FRONTEND_DIST / "settings.html"
        if settings_path.exists():
            url = f"file://{settings_path}"
            self._window = webview.create_window(
                title="SmoleParote Settings",
                url=url,
                js_api=self._api,
                width=420,
                height=520,
                resizable=False,
                hidden=True,
            )
        else:
            logger.info("Settings frontend not found, using fallback HTML")
            self._window = webview.create_window(
                title="SmoleParote Settings",
                html=FALLBACK_SETTINGS_HTML,
                js_api=self._api,
                width=420,
                height=520,
                resizable=False,
                hidden=True,
            )
        return self._window

    def show(self) -> None:
        if self._window is not None:
            try:
                self._window.show()
            except Exception:
                logger.debug("Could not show settings window", exc_info=True)
