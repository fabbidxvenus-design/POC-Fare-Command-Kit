"""Tests for capturer/server_manager.py.

Feature: auto-capture-screenshot
Property 7: server lifecycle — only stop servers started by this tool.
Unit tests: is_running(), start() timeout.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from capturer.server_manager import ServerManager
from capturer.exceptions import ServerStartupError


# ---------------------------------------------------------------------------
# Property 7: server lifecycle — only stop server started by this tool
# Validates: Requirements 1.5, 1.6
# ---------------------------------------------------------------------------

@given(was_already_running=st.booleans())
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_stop_only_terminates_if_started_by_us(was_already_running):
    """Feature: auto-capture-screenshot, Property 7: server lifecycle
    Validates: Requirements 1.5, 1.6

    If the server was already running before start() was called,
    stop() must NOT terminate any process.
    If the server was started by ServerManager, stop() MUST terminate it.
    """
    sm = ServerManager(Path("/fake/app"))
    mock_proc = MagicMock()

    if was_already_running:
        # Server was pre-existing — _started_by_us should be False
        sm._started_by_us = False
        sm._vite_proc = None
        sm.stop()
        mock_proc.terminate.assert_not_called()
    else:
        # Server was started by us
        sm._started_by_us = True
        sm._vite_proc = mock_proc
        mock_proc.wait.return_value = 0
        sm.stop()
        mock_proc.terminate.assert_called_once()
        assert sm._started_by_us is False
        assert sm._vite_proc is None


# ---------------------------------------------------------------------------
# Unit tests: is_running()
# Validates: Requirements 1.1, 1.3
# ---------------------------------------------------------------------------

def test_is_running_returns_true_on_200():
    """is_running() returns True when server responds HTTP 200."""
    sm = ServerManager(Path("/fake/app"), vite_port=5173)
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.__enter__ = lambda s: mock_resp
    mock_resp.__exit__ = MagicMock(return_value=False)

    with patch("capturer.server_manager._urllib.urlopen", return_value=mock_resp):
        assert sm.is_running(5173) is True


def test_is_running_returns_false_on_connection_error():
    """is_running() returns False when connection is refused."""
    sm = ServerManager(Path("/fake/app"), vite_port=5173)
    with patch("capturer.server_manager._urllib.urlopen", side_effect=OSError("refused")):
        assert sm.is_running(5173) is False


# ---------------------------------------------------------------------------
# Unit tests: start() timeout
# Validates: Requirements 1.3, 1.4
# ---------------------------------------------------------------------------

def test_start_raises_server_startup_error_on_timeout():
    """start() raises ServerStartupError if server doesn't become ready within timeout."""
    sm = ServerManager(Path("/fake/app"), vite_port=5173)
    mock_proc = MagicMock()

    with patch.object(sm, "is_running", return_value=False), \
         patch("capturer.server_manager.subprocess.Popen", return_value=mock_proc), \
         patch("capturer.server_manager._STARTUP_TIMEOUT", 0.1), \
         patch("capturer.server_manager._POLL_INTERVAL", 0.05):
        try:
            sm.start()
            assert False, "Expected ServerStartupError"
        except ServerStartupError as e:
            assert "5173" in str(e)
        mock_proc.terminate.assert_called()


def test_start_skips_launch_if_already_running():
    """start() does not launch subprocess if server is already running."""
    sm = ServerManager(Path("/fake/app"), vite_port=5173)
    with patch.object(sm, "is_running", return_value=True), \
         patch("capturer.server_manager.subprocess.Popen") as mock_popen:
        sm.start()
        mock_popen.assert_not_called()
        assert sm._started_by_us is False
