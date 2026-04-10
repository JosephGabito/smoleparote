"""Tiny diagnostics: rotating log file and clipboard-copyable summary.

Logs to ~/Library/Logs/SmoleParote/smoleparote.log (2MB max, 1 backup).
"""

import logging
import pathlib
import platform
import subprocess
import sys
from logging.handlers import RotatingFileHandler

LOG_DIR = pathlib.Path.home() / "Library" / "Logs" / "SmoleParote"
LOG_FILE = LOG_DIR / "smoleparote.log"
_MAX_BYTES = 2 * 1024 * 1024  # 2MB
_BACKUP_COUNT = 1


def configure_file_logging() -> None:
    """Add a rotating file handler to the root logger."""
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            LOG_FILE, maxBytes=_MAX_BYTES, backupCount=_BACKUP_COUNT
        )
        handler.setFormatter(logging.Formatter(
            "%(asctime)s [%(name)s] %(levelname)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
        logging.getLogger().addHandler(handler)
    except Exception:
        logging.getLogger(__name__).warning(
            "Could not set up file logging", exc_info=True
        )


def get_diagnostics_text() -> str:
    """Return a compact diagnostics summary (version info + last 100 log lines)."""
    lines = [
        "SmoleParote v0.1.0",
        f"Python {sys.version.split()[0]}",
        f"macOS {platform.mac_ver()[0]}",
        f"Arch {platform.machine()}",
        "",
        "--- Recent logs ---",
    ]

    try:
        if LOG_FILE.exists():
            log_lines = LOG_FILE.read_text(errors="replace").splitlines()
            lines.extend(log_lines[-100:])
        else:
            lines.append("No log file found.")
    except Exception:
        lines.append("Could not read log file.")

    return "\n".join(lines)


def copy_diagnostics_to_clipboard() -> None:
    """Copy diagnostics text to the system clipboard."""
    text = get_diagnostics_text()
    subprocess.run(
        ["pbcopy"], input=text.encode("utf-8"), check=False, timeout=5
    )
