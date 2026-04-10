"""Single-instance guard using fcntl file locking.

Prevents a second SmoleParote process from starting, which would create
duplicate tray icons, duplicate hotkey listeners, and double-paste bugs.

The lock file is at ~/Library/Application Support/SmoleParote/smoleparote.lock.
It is held for the lifetime of the process via LOCK_EX|LOCK_NB.
"""

import fcntl
import logging
import pathlib
from typing import IO

logger = logging.getLogger(__name__)

_LOCK_PATH = pathlib.Path.home() / "Library" / "Application Support" / "SmoleParote" / "smoleparote.lock"

# Module-level reference prevents GC from closing the fd and releasing the lock.
_lock_fd: IO | None = None


def acquire() -> bool:
    """Try to acquire the instance lock. Returns True if this is the only instance."""
    global _lock_fd
    _LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        _lock_fd = open(_LOCK_PATH, "w")
        fcntl.flock(_lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _lock_fd.write(str(__import__("os").getpid()))
        _lock_fd.flush()
        return True
    except (IOError, OSError):
        if _lock_fd is not None:
            _lock_fd.close()
            _lock_fd = None
        return False
