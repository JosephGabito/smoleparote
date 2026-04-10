"""macOS menu bar (tray) icon using pyobjc.

Creates a minimal NSStatusItem with Settings, Copy Diagnostics, and Quit
menu items. Must be initialized from the main AppKit thread (use callAfter).
"""

import logging
import sys
from collections.abc import Callable

logger = logging.getLogger(__name__)


def _define_delegate_class() -> type:
    """Define the ObjC delegate class once (pyobjc registers globally)."""
    import AppKit  # type: ignore[import-untyped]

    class _TrayDelegate(AppKit.NSObject):
        def openSettings_(self, sender: object) -> None:
            cb = getattr(self, "_on_settings", None)
            if callable(cb):
                cb()

        def copyDiagnostics_(self, sender: object) -> None:
            try:
                from smoleparote.infrastructure.diagnostics import copy_diagnostics_to_clipboard

                copy_diagnostics_to_clipboard()
            except Exception:
                logger.debug("Failed to copy diagnostics", exc_info=True)

    return _TrayDelegate


_DelegateClass: type | None = None


def create_tray_icon(on_settings: Callable[[], None]) -> None:
    """Create the menu bar status item. Call from the main thread or via callAfter."""
    global _DelegateClass
    try:
        import AppKit  # type: ignore[import-untyped]

        if _DelegateClass is None:
            _DelegateClass = _define_delegate_class()

        delegate = _DelegateClass.alloc().init()
        delegate._on_settings = on_settings  # type: ignore[attr-defined]

        status_bar = AppKit.NSStatusBar.systemStatusBar()
        status_item = status_bar.statusItemWithLength_(AppKit.NSVariableStatusItemLength)

        button = status_item.button()
        if button is not None:
            button.setTitle_("\u25cf")  # Filled circle

        menu = AppKit.NSMenu.alloc().init()

        settings_item = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Settings\u2026", "openSettings:", ","
        )
        settings_item.setTarget_(delegate)
        menu.addItem_(settings_item)

        diag_item = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Copy Diagnostics", "copyDiagnostics:", ""
        )
        diag_item.setTarget_(delegate)
        menu.addItem_(diag_item)

        menu.addItem_(AppKit.NSMenuItem.separatorItem())

        quit_item = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit SmoleParote", "terminate:", "q"
        )
        menu.addItem_(quit_item)

        status_item.setMenu_(menu)

        # Prevent garbage collection
        create_tray_icon._status_item = status_item  # type: ignore[attr-defined]
        create_tray_icon._delegate = delegate  # type: ignore[attr-defined]

        logger.info("Tray icon created")
    except Exception:
        logger.exception("Failed to create tray icon")
        sys.exit(1)
