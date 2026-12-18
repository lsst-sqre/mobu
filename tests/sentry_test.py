"""Tests for the Sentry instrumentation helpers."""

from __future__ import annotations

import pytest
import respx
import sentry_sdk
from httpx2 import AsyncClient
from safir.testing.sentry import Captured

from mobu import __version__
from mobu.sentry import capturing_phase, sentry_init


def test_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    """Phases are still timed and errors raised if Sentry is disabled."""
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    sentry_init()
    assert not sentry_sdk.is_initialized()

    with (
        pytest.raises(ValueError, match="bad thing"),
        capturing_phase("some phase") as stopwatch,
    ):
        raise ValueError("bad thing")
    assert stopwatch.elapsed.total_seconds() > 0


def test_phase_error(sentry_items: Captured) -> None:
    with sentry_sdk.isolation_scope():
        with (
            pytest.raises(ValueError, match="bad thing"),
            capturing_phase("some phase"),
        ):
            raise ValueError("bad thing")
        sentry_sdk.capture_message("after")

    error, after = sentry_items.errors
    assert error["tags"]["phase"] == "some phase"
    assert error["contexts"]["phase"]["phase"] == "some phase"
    assert error["contexts"]["phase"]["started_at"]
    assert "phase" not in after.get("tags", {})
    assert "phase" not in after["contexts"]

    assert error["release"] == __version__
    assert error["environment"] == "pytest"
    assert error["fingerprint"] == [
        "{{ default }}",
        "{{ tags.flock }}",
        "{{ tags.business }}",
        "{{ tags.notebook }}",
        "{{ tags.cell }}",
        "pytest",
    ]
    for frame in error["exception"]["values"][0]["stacktrace"]["frames"]:
        assert "vars" not in frame


@pytest.mark.asyncio
async def test_no_tracing(
    sentry_items: Captured, httpx2_mock: respx.Router
) -> None:
    """No spans are sent, and no trace headers are sent to other services."""
    route = httpx2_mock.get("https://example.com/").respond(200)
    with capturing_phase("some phase"):
        async with AsyncClient() as client:
            await client.get("https://example.com/")

    assert sentry_items.spans == []
    request = route.calls.last.request
    assert "sentry-trace" not in request.headers
    assert "baggage" not in request.headers
