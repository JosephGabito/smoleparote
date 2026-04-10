"""macOS permission checks for Microphone, Accessibility, and Input Monitoring.

Microphone: AVFoundation (dynamically loaded, no extra pip dep).
Accessibility: ApplicationServices.AXIsProcessTrusted().
Input Monitoring: IOKit.IOHIDCheckAccess(kIOHIDRequestTypeListenEvent) via ctypes.

Input Monitoring is a separate permission from Accessibility on macOS 10.15+.
Global hotkey listeners (pynput) require it to receive keystrokes from other apps.
Without it, the hotkey silently fails even if Accessibility is granted.
"""

import ctypes
import ctypes.util
import logging
import subprocess

logger = logging.getLogger(__name__)


def check_microphone_permission() -> str:
    """Return 'granted', 'denied', 'not_determined', or 'unknown'."""
    try:
        import objc  # type: ignore[import-untyped]
        from Foundation import NSBundle  # type: ignore[import-untyped]

        bundle = NSBundle.bundleWithPath_(
            "/System/Library/Frameworks/AVFoundation.framework"
        )
        if not bundle or not bundle.load():
            return "unknown"

        AVCaptureDevice = objc.lookUpClass("AVCaptureDevice")
        # AVMediaTypeAudio = "soun"
        status = AVCaptureDevice.authorizationStatusForMediaType_("soun")
        # 0=notDetermined, 1=restricted, 2=denied, 3=authorized
        return {0: "not_determined", 1: "denied", 2: "denied", 3: "granted"}.get(
            status, "unknown"
        )
    except Exception:
        logger.debug("Microphone permission check failed", exc_info=True)
        return "unknown"


def check_accessibility_permission() -> bool:
    """Return True if the process has Accessibility permission."""
    try:
        from ApplicationServices import AXIsProcessTrusted  # type: ignore[import-untyped]

        return bool(AXIsProcessTrusted())
    except Exception:
        logger.debug("Accessibility permission check failed", exc_info=True)
        return False


def check_input_monitoring_permission() -> bool:
    """Return True if the process can receive keystrokes from other apps.

    Uses IOHIDCheckAccess(kIOHIDRequestTypeListenEvent) from IOKit.
    Returns True on older macOS versions where Input Monitoring was not
    a separate permission (pre-10.15), or if the check cannot be performed.
    """
    try:
        iokit_path = ctypes.util.find_library("IOKit")
        if not iokit_path:
            return True  # Can't check — assume granted
        iokit = ctypes.cdll.LoadLibrary(iokit_path)
        iokit.IOHIDCheckAccess.restype = ctypes.c_bool
        iokit.IOHIDCheckAccess.argtypes = [ctypes.c_int]
        # kIOHIDRequestTypeListenEvent = 1
        return bool(iokit.IOHIDCheckAccess(1))
    except (OSError, AttributeError):
        # IOHIDCheckAccess not available (pre-10.15) — permission not required
        return True
    except Exception:
        logger.debug("Input Monitoring permission check failed", exc_info=True)
        return True  # Fail open — don't block startup over a check failure


def open_accessibility_settings() -> None:
    subprocess.Popen([
        "open",
        "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility",
    ])


def open_microphone_settings() -> None:
    subprocess.Popen([
        "open",
        "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone",
    ])


def open_input_monitoring_settings() -> None:
    subprocess.Popen([
        "open",
        "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent",
    ])
