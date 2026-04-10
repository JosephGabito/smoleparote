"""py2app build configuration for SmoleParote.app.

Usage:
    python setup_app.py py2app

Produces dist/SmoleParote.app — a self-contained macOS application bundle.
"""

import os
from setuptools import setup

APP = ["src/smoleparote/interfaces/app.py"]

# Collect frontend dist files, preserving directory structure.
data_files: list[tuple[str, list[str]]] = []
frontend_dist = "frontend/dist"
if os.path.isdir(frontend_dist):
    for dirpath, _dirnames, filenames in os.walk(frontend_dist):
        if filenames:
            files = [os.path.join(dirpath, f) for f in filenames]
            data_files.append((dirpath, files))

OPTIONS = {
    "argv_emulation": False,
    "plist": {
        "CFBundleName": "SmoleParote",
        "CFBundleDisplayName": "SmoleParote",
        "CFBundleIdentifier": "com.smoleparote.app",
        "CFBundleVersion": "0.1.0",
        "CFBundleShortVersionString": "0.1.0",
        "LSUIElement": True,  # Menu bar app — no dock icon
        "NSMicrophoneUsageDescription": (
            "SmoleParote needs microphone access to record audio for local dictation."
        ),
        "LSMinimumSystemVersion": "13.0",
    },
    "packages": [
        "smoleparote",
        "faster_whisper",
        "ctranslate2",
        "sounddevice",
        "numpy",
        "pynput",
        "pydantic",
        "pydantic_core",
        "webview",
        "bottle",
    ],
    "includes": [
        "AppKit",
        "Foundation",
        "Quartz",
        "ApplicationServices",
        "objc",
    ],
    "site_packages": True,
}

# Use app icon if available
icon_path = "resources/AppIcon.icns"
if os.path.exists(icon_path):
    OPTIONS["iconfile"] = icon_path

setup(
    name="SmoleParote",
    app=APP,
    data_files=data_files,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
