"""macOS Launch Agent management for login-item support.

Writes a LaunchAgent plist to ~/Library/LaunchAgents/ and loads/unloads it
via launchctl.

When running as a packaged .app, the plist uses `open /path/to/SmoleParote.app`.
When running in development, it falls back to the console script or python -m.
"""

import logging
import pathlib
import plistlib
import shutil
import subprocess
import sys

logger = logging.getLogger(__name__)

_LABEL = "com.smoleparote.app"
_PLIST_PATH = pathlib.Path.home() / "Library" / "LaunchAgents" / f"{_LABEL}.plist"


def _find_app_command() -> list[str]:
    """Find the command to launch SmoleParote."""
    # Packaged .app: sys.executable is at SmoleParote.app/Contents/MacOS/SmoleParote
    if getattr(sys, "frozen", False):
        bundle_path = pathlib.Path(sys.executable).parent.parent.parent
        return ["open", str(bundle_path)]

    # Development: try console script
    path = shutil.which("smoleparote")
    if path:
        return [str(pathlib.Path(path).resolve())]
    return [str(pathlib.Path(sys.executable).resolve()), "-m", "smoleparote.interfaces.app"]


def is_enabled() -> bool:
    """Check if the LaunchAgent plist exists."""
    return _PLIST_PATH.exists()


def enable() -> None:
    """Create the LaunchAgent plist and load it. Raises on failure."""
    command = _find_app_command()
    plist = {
        "Label": _LABEL,
        "ProgramArguments": command,
        "RunAtLoad": True,
        "KeepAlive": False,
    }

    _PLIST_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Unload first if already loaded (idempotent)
    if _PLIST_PATH.exists():
        subprocess.run(
            ["launchctl", "unload", "-w", str(_PLIST_PATH)],
            capture_output=True,
        )

    _PLIST_PATH.write_bytes(plistlib.dumps(plist))

    result = subprocess.run(
        ["launchctl", "load", "-w", str(_PLIST_PATH)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        _PLIST_PATH.unlink(missing_ok=True)
        raise RuntimeError(f"launchctl load failed: {result.stderr.strip()}")

    logger.info("Launch agent enabled: %s → %s", _PLIST_PATH, command)


def disable() -> None:
    """Unload and remove the LaunchAgent plist. Raises on failure."""
    if not _PLIST_PATH.exists():
        logger.info("Launch agent already disabled")
        return

    result = subprocess.run(
        ["launchctl", "unload", "-w", str(_PLIST_PATH)],
        capture_output=True,
        text=True,
    )
    _PLIST_PATH.unlink(missing_ok=True)

    if result.returncode != 0:
        logger.warning("launchctl unload returned %d: %s", result.returncode, result.stderr.strip())

    logger.info("Launch agent disabled")
