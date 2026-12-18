"""Time how long operations take."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

__all__ = ["Stopwatch"]


class Stopwatch:
    """Time an operation, starting when this object is created.

    Attributes
    ----------
    started_at
        When the operation started.
    """

    def __init__(self) -> None:
        self.started_at = datetime.now(tz=UTC)
        self._start = time.perf_counter()

    @property
    def elapsed(self) -> timedelta:
        """Time since the operation started."""
        return timedelta(seconds=time.perf_counter() - self._start)
