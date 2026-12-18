"""Helpers for sentry instrumentation."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

import sentry_sdk
from safir.sentry import initialize_sentry, should_enable_sentry
from sentry_sdk.types import Event, Hint

from mobu import __version__
from mobu.stopwatch import Stopwatch

__all__ = [
    "add_fingerprint",
    "capturing_isolation_scope",
    "capturing_phase",
    "sentry_init",
]

_FINGERPRINT = [
    "{{ tags.flock }}",
    "{{ tags.business }}",
    "{{ tags.notebook }}",
    "{{ tags.cell }}",
]
"""Tags that force separate Sentry issues when they differ."""


def add_fingerprint(event: Event, _: Hint) -> Event:
    """Add tags to fingerprint so that distinct issues are created.

    This is an event processor instead of a ``before_send`` handler because
    `safir.sentry.initialize_sentry` sets its own ``before_send`` handler,
    which runs after all event processors.
    """
    fingerprint = event.get("fingerprint", [])

    # Event processors are never removed, so this may run more than once if
    # Sentry is initialized more than once, such as in the test suite.
    missing = [f for f in _FINGERPRINT if f not in fingerprint]
    event["fingerprint"] = [*fingerprint, *missing]
    return event


@contextmanager
def capturing_phase(phase: str) -> Generator[Stopwatch]:
    """Time a phase of a business and capture any errors during it.

    The name and start time of the phase are added to any error events that
    get sent to Sentry. Errors are captured here, rather than only at the
    business level, so that they are sent while that information is set.

    Parameters
    ----------
    phase
        Name of the phase.

    Yields
    ------
    Stopwatch
        Stopwatch started at the beginning of the phase.
    """
    stopwatch = Stopwatch()
    sentry_sdk.get_isolation_scope().set_context(
        "phase", {"phase": phase, "started_at": stopwatch.started_at}
    )
    sentry_sdk.get_isolation_scope().set_tag("phase", phase)
    try:
        yield stopwatch
    except Exception as e:
        # Even though we're capturing exceptions at the business level, Sentry
        # knows not to send them twice.
        sentry_sdk.capture_exception(e)
        raise
    finally:
        sentry_sdk.get_isolation_scope().remove_context("phase")
        sentry_sdk.get_isolation_scope().remove_tag("phase")


@contextmanager
def capturing_isolation_scope() -> Generator:
    """Run in a new isolation scope and capture any uncaught errors."""
    with sentry_sdk.isolation_scope():
        try:
            yield
        except Exception as exc:
            sentry_sdk.capture_exception(exc)
            raise


def sentry_init(**additional_kwargs: Any) -> None:
    """Initialize Sentry to report errors, but not traces.

    This does nothing if the ``SENTRY_DSN`` environment variable is not set.

    Parameters
    ----------
    **additional_kwargs
        Additional arguments to pass to ``sentry_sdk.init``. Tests need this
        to use `safir.testing.sentry.capture_sentry`.
    """
    if not should_enable_sentry():
        return
    sentry_sdk.get_global_scope().add_event_processor(add_fingerprint)

    # Even if tracing is disabled, Sentry adds trace headers to outgoing
    # requests by default. They would all have the same trace ID, so the
    # services mobu calls would treat all of its requests as one trace.
    initialize_sentry(
        release=__version__, trace_propagation_targets=[], **additional_kwargs
    )
