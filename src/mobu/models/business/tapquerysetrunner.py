"""Models for the TAPQuerySetRunner monkey business."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field

from .base import BusinessConfig
from .tap import TAPBusinessOptions

__all__ = [
    "TAPQuerySet",
    "TAPQuerySetRunnerConfig",
    "TAPQuerySetRunnerOptions",
]


class TAPQuerySet(StrEnum):
    """Supported query sets for the TAP query set runner."""

    # Must be kept in sync with the directories under data/tapquerysetrunner.
    DP01 = "dp0.1"
    DP02 = "dp0.2"
    DP02_LONG_SCANS = "dp0.2-long-scans"
    DP02_MED_SCANS = "dp0.2-med-scans"
    DP2 = "dp2"


class TAPQuerySetRunnerOptions(TAPBusinessOptions):
    """Options for TAPQueryRunner monkey business."""

    query_set: TAPQuerySet = Field(
        TAPQuerySet.DP01,
        title="Which query template set to use for a TapQueryRunner",
        examples=[TAPQuerySet.DP02],
    )


class TAPQuerySetRunnerConfig(BusinessConfig):
    """Configuration specialization for TAPQuerySetRunner."""

    type: Literal["TAPQuerySetRunner"] = Field(
        ..., title="Type of business to run"
    )

    options: TAPQuerySetRunnerOptions = Field(
        default_factory=TAPQuerySetRunnerOptions,
        title="Options for the monkey business",
    )
