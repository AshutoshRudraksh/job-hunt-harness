"""Event log append path (PLAN v0.3.1 §2.1)."""

from .append import LockUnavailableError, append_line

__all__ = ["LockUnavailableError", "append_line"]
