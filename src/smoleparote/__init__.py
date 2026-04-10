"""SmoleParote — local-first dictation utility for macOS."""

import os
import pathlib
import sys

APP_NAME = "SmoleParote"
BUNDLE_ID = "com.smoleparote.app"
VERSION = "0.1.0"


def get_resource_path() -> pathlib.Path:
    """Root path for bundled resources.

    In development: project root (where frontend/ lives).
    In .app bundle: Contents/Resources/ (where py2app places data_files).
    """
    if getattr(sys, "frozen", False):
        return pathlib.Path(os.environ.get("RESOURCEPATH", ""))
    # Dev mode: src/smoleparote/__init__.py → src/smoleparote → src → project root
    return pathlib.Path(__file__).resolve().parent.parent.parent
