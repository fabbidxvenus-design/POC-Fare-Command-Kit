"""Custom exceptions for the capturer package."""


class CaptureError(Exception):
    """Base exception for all capturer errors."""


class ServerStartupError(CaptureError):
    """Raised when the app server fails to start within the timeout."""


class CaptureRunError(CaptureError):
    """Raised when all sections of a screen fail to capture."""


class ScreenNotFoundError(CaptureError):
    """Raised when a screen name is not found in screen_map."""
