"""Application entry point. Wires dependencies and starts the event loop."""

import logging
import sys

import webview  # type: ignore[import-untyped]

from smoleparote.application.dictation_service import DictationService
from smoleparote.application.settings import OutputMode
from smoleparote.infrastructure.audio_recorder import SounddeviceRecorder
from smoleparote.infrastructure.diagnostics import configure_file_logging
from smoleparote.infrastructure import instance_lock
from smoleparote.infrastructure.hotkey_listener import HotkeyListener
from smoleparote.infrastructure.macos_text_output import MacOSTextOutputter
from smoleparote.infrastructure.permissions import (
    check_accessibility_permission,
    check_input_monitoring_permission,
    check_microphone_permission,
)
from smoleparote.infrastructure.settings_store import JsonSettingsStore
from smoleparote.infrastructure.whisper_transcriber import WhisperTranscriber
from smoleparote.interfaces.overlay import OverlayNotifier
from smoleparote.interfaces.settings_window import SettingsAPI, SettingsWindow
from smoleparote.interfaces.tray import create_tray_icon

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
configure_file_logging()
logger = logging.getLogger(__name__)


def _preflight_permissions() -> None:
    """Check required macOS permissions and log clear warnings if missing."""
    ax = check_accessibility_permission()
    mic = check_microphone_permission()
    im = check_input_monitoring_permission()

    if not ax:
        logger.warning(
            "Accessibility permission NOT granted. "
            "Text insertion will not work. "
            "Grant in: System Settings > Privacy & Security > Accessibility"
        )

    if not im:
        logger.warning(
            "Input Monitoring permission NOT granted. "
            "Global hotkey will not receive keystrokes from other apps. "
            "Grant in: System Settings > Privacy & Security > Input Monitoring"
        )

    if mic == "denied":
        logger.warning(
            "Microphone permission DENIED. Recording will fail. "
            "Grant in: System Settings > Privacy & Security > Microphone"
        )
    elif mic == "not_determined":
        logger.info("Microphone permission not yet requested — macOS will prompt on first recording")
    elif mic == "unknown":
        logger.info("Could not determine microphone permission status")
    else:
        logger.info("Microphone permission: granted")

    logger.info("Accessibility: %s", "granted" if ax else "NOT granted")
    logger.info("Input Monitoring: %s", "granted" if im else "NOT granted")


def main() -> None:
    if not instance_lock.acquire():
        logger.error("Another instance of SmoleParote is already running.")
        print("SmoleParote is already running.", file=sys.stderr)
        sys.exit(1)

    logger.info("Starting SmoleParote...")

    # Preflight
    _preflight_permissions()

    # Settings
    settings_store = JsonSettingsStore()
    settings = settings_store.load()
    logger.info(
        "Settings: hotkey=%s model=%s output=%s",
        settings.hotkey, settings.model_size, settings.output_mode.value,
    )

    # Infrastructure
    recorder = SounddeviceRecorder()
    transcriber = WhisperTranscriber(model_size=settings.model_size)
    outputter = MacOSTextOutputter(
        clipboard_only=settings.output_mode == OutputMode.CLIPBOARD_ONLY,
    )

    # Interface — overlay
    notifier = OverlayNotifier()
    notifier.create_window()

    # Application — dictation service
    service = DictationService(
        recorder=recorder,
        transcriber=transcriber,
        outputter=outputter,
        notifier=notifier,
    )

    # Infrastructure — hotkey
    hotkey = HotkeyListener(
        keys=settings.hotkey,
        on_activate=service.start_recording,
        on_deactivate=service.stop_recording,
    )

    # Interface — settings window
    settings_api = SettingsAPI(
        store=settings_store,
        hotkey_listener=hotkey,
        transcriber=transcriber,
        outputter=outputter,
    )
    settings_window = SettingsWindow(api=settings_api)
    settings_window.create_window()

    def on_webview_ready() -> None:
        """Called after pywebview event loop is running."""
        try:
            from PyObjCTools.AppHelper import callAfter  # type: ignore[import-untyped]

            callAfter(lambda: create_tray_icon(on_settings=settings_window.show))
        except Exception:
            logger.warning("Could not create tray icon", exc_info=True)

        logger.info("Loading transcription model (first run downloads ~75MB)...")
        transcriber.load_model()
        if transcriber.model_loaded:
            logger.info("Model ready")
        else:
            logger.error("Model failed to load — dictation will not work until resolved")

        hotkey.start()
        logger.info("SmoleParote is running. Quit from menu bar.")

    try:
        webview.start(func=on_webview_ready, debug=False)
    except KeyboardInterrupt:
        pass
    finally:
        hotkey.stop()
        logger.info("SmoleParote stopped")
        sys.exit(0)


if __name__ == "__main__":
    main()
