"""ServerManager — manage Vite dev server and Mock server as subprocesses."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Optional

try:
    import urllib.request as _urllib
except ImportError:
    _urllib = None  # type: ignore

from .exceptions import ServerStartupError

_STARTUP_TIMEOUT = 30  # seconds
_POLL_INTERVAL = 0.5   # seconds


class ServerManager:
    """Manage Vite dev server (and optionally Mock server) as subprocesses.

    Tracks whether each server was started by this instance so that stop()
    only terminates servers it launched — not ones already running.
    """

    def __init__(
        self,
        app_dir: Path,
        vite_port: int = 5173,
        mock_port: int = 3010,
    ) -> None:
        self.app_dir = Path(app_dir)
        self.vite_port = vite_port
        self.mock_port = mock_port
        self._vite_proc: Optional[subprocess.Popen] = None
        self._started_by_us: bool = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def is_running(self, port: int) -> bool:
        """Return True if localhost:{port} responds with HTTP 200."""
        try:
            with _urllib.urlopen(f"http://localhost:{port}", timeout=2) as resp:
                return resp.status == 200
        except Exception:
            return False

    def start(self) -> None:
        """Start Vite dev server if not already running.

        Waits up to 30 seconds for the server to become ready.
        Raises ServerStartupError on timeout.
        """
        if self.is_running(self.vite_port):
            self._started_by_us = False
            return

        self._vite_proc = subprocess.Popen(
            ["npm", "run", "dev"],
            cwd=self.app_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=True,
        )
        self._started_by_us = True

        deadline = time.monotonic() + _STARTUP_TIMEOUT
        while time.monotonic() < deadline:
            if self.is_running(self.vite_port):
                return
            time.sleep(_POLL_INTERVAL)

        # Timeout — clean up and raise
        self._vite_proc.terminate()
        self._vite_proc = None
        self._started_by_us = False
        raise ServerStartupError(
            f"Vite dev server did not start within {_STARTUP_TIMEOUT}s "
            f"(port {self.vite_port})"
        )

    def stop(self) -> None:
        """Stop the Vite server only if this instance started it."""
        if not self._started_by_us:
            return
        if self._vite_proc is not None:
            self._vite_proc.terminate()
            try:
                self._vite_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._vite_proc.kill()
            self._vite_proc = None
        self._started_by_us = False

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "ServerManager":
        self.start()
        return self

    def __exit__(self, *args) -> None:
        self.stop()
