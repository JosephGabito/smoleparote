"""py2app build configuration for SmoleParote.app.

Usage:
    python setup_app.py py2app

Produces dist/SmoleParote.app — a self-contained macOS application bundle.
"""

import os
from setuptools import setup
from setuptools.dist import Distribution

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
    "includes": [
        "AppKit",
        "Cocoa",
        "Foundation",
        "Quartz",
        "ApplicationServices",
        "WebKit",
        "PyObjCTools.AppHelper",
        "objc",
        "webview.platforms.cocoa",
        "pynput._util.darwin",
        "pynput._util.darwin_vks",
        "pynput.keyboard._darwin",
        "pynput.mouse._darwin",
    ],
    "packages": ["smoleparote"],
    "excludes": [
        "test",
        "tests",
        "pytest",
        "_pytest",
        "setuptools",
        "pip",
        "sympy",
        "onnxruntime",
        "numpy.tests",
        "numpy.testing",
        "webview.platforms.android",
        "webview.platforms.cef",
        "webview.platforms.edgechromium",
        "webview.platforms.gtk",
        "webview.platforms.mshtml",
        "webview.platforms.qt",
        "webview.platforms.winforms",
        "pynput._util.uinput",
        "pynput._util.win32",
        "pynput._util.win32_vks",
        "pynput._util.xorg",
        "pynput._util.xorg_keysyms",
        "pynput.keyboard._uinput",
        "pynput.keyboard._win32",
        "pynput.keyboard._xorg",
        "pynput.mouse._win32",
        "pynput.mouse._xorg",
    ],
}

# Use app icon if available
icon_path = "resources/AppIcon.icns"
if os.path.exists(icon_path):
    OPTIONS["iconfile"] = icon_path


class Py2AppDistribution(Distribution):
    """Packaging-only distribution that hides PEP 621 dependency metadata."""

    def __init__(self, attrs=None):
        attrs = dict(attrs or {})
        attrs.pop("install_requires", None)
        super().__init__(attrs)
        self.install_requires = None

    def _finalize_requires(self):
        super()._finalize_requires()
        self.install_requires = []
        self.metadata.install_requires = []

setup(
    name="SmoleParote",
    app=APP,
    data_files=data_files,
    options={"py2app": OPTIONS},
    distclass=Py2AppDistribution,
)
