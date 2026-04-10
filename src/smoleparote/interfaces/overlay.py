"""pywebview overlay window for minimal UI feedback.

Shows a small frameless, always-on-top, transparent window with:
- Pulsing dot while recording
- Brief success/error message
- Auto-hides after feedback
"""

import json
import logging
import pathlib
import threading

import webview  # type: ignore[import-untyped]

logger = logging.getLogger(__name__)

from smoleparote import get_resource_path

FRONTEND_DIST = get_resource_path() / "frontend" / "dist"
FALLBACK_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: transparent; font-family: -apple-system, sans-serif;
    display: flex; align-items: center; justify-content: center;
    height: 100vh; overflow: hidden;
  }
  .container {
    background: rgba(30,30,30,0.92); border-radius: 12px;
    padding: 10px 18px; display: flex; align-items: center; gap: 10px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3); max-width: 320px;
  }
  .dot {
    width: 10px; height: 10px; border-radius: 50%;
    background: #ff3b30; flex-shrink: 0;
  }
  .dot.recording { animation: pulse 1s ease-in-out infinite; }
  .dot.success { background: #30d158; }
  .dot.error { background: #ff9500; }
  .msg { color: #fff; font-size: 13px; white-space: nowrap;
         overflow: hidden; text-overflow: ellipsis; }
  .hidden { display: none; }
  @keyframes pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.5; transform: scale(1.3); }
  }
</style>
</head>
<body>
<div class="container hidden" id="root">
  <div class="dot" id="dot"></div>
  <span class="msg" id="msg"></span>
</div>
<script>
  const root = document.getElementById('root');
  const dot = document.getElementById('dot');
  const msg = document.getElementById('msg');
  let hideTimer = null;

  window.setOverlayState = function(state, message) {
    clearTimeout(hideTimer);
    root.className = 'container';
    dot.className = 'dot';

    if (state === 'recording') {
      dot.classList.add('recording');
      msg.textContent = 'Listening...';
    } else if (state === 'success') {
      dot.classList.add('success');
      msg.textContent = message || 'Done';
      hideTimer = setTimeout(() => { root.classList.add('hidden'); }, 2000);
    } else if (state === 'error') {
      dot.classList.add('error');
      msg.textContent = message || 'Error';
      hideTimer = setTimeout(() => { root.classList.add('hidden'); }, 3000);
    } else {
      root.classList.add('hidden');
    }
  };
</script>
</body>
</html>
"""


class OverlayNotifier:
    """Drives the pywebview overlay window."""

    def __init__(self) -> None:
        self._window: webview.Window | None = None
        self._hide_timer: threading.Timer | None = None

    def create_window(self) -> webview.Window:
        """Create the overlay window. Must be called before webview.start()."""
        index_path = FRONTEND_DIST / "index.html"
        if index_path.exists():
            url = f"file://{index_path}"
            self._window = webview.create_window(
                title="",
                url=url,
                width=340,
                height=60,
                x=100,
                y=40,
                frameless=True,
                on_top=True,
                transparent=True,
                hidden=True,
            )
        else:
            logger.info("Frontend build not found, using fallback HTML")
            self._window = webview.create_window(
                title="",
                html=FALLBACK_HTML,
                width=340,
                height=60,
                x=100,
                y=40,
                frameless=True,
                on_top=True,
                transparent=True,
                hidden=True,
            )
        return self._window

    def _eval(self, state: str, message: str = "") -> None:
        if self._window is None:
            return
        escaped = json.dumps(message)
        try:
            self._window.show()
            self._window.evaluate_js(f"window.setOverlayState('{state}', {escaped})")
        except Exception:
            logger.debug("Overlay eval failed", exc_info=True)

    def show_recording(self) -> None:
        self._cancel_hide()
        self._eval("recording")

    def show_success(self, message: str, paste_attempted: bool) -> None:
        # Text is always on clipboard. Paste is best-effort and unverifiable.
        # Show the transcription without claiming insertion — clipboard is the guarantee.
        self._eval("success", message)
        self._schedule_hide(2.0)

    def show_error(self, message: str) -> None:
        self._eval("error", message)
        self._schedule_hide(3.0)

    def hide(self) -> None:
        if self._window is not None:
            try:
                self._window.hide()
            except Exception:
                pass

    def _schedule_hide(self, delay: float) -> None:
        self._cancel_hide()
        self._hide_timer = threading.Timer(delay, self.hide)
        self._hide_timer.daemon = True
        self._hide_timer.start()

    def _cancel_hide(self) -> None:
        if self._hide_timer is not None:
            self._hide_timer.cancel()
            self._hide_timer = None
