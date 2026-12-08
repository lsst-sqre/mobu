"""Models for the SIAQuerySetRunner monkey business."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, override

from astropy.time import Time
from pydantic import BaseModel, Field

from .base import BusinessConfig, BusinessData, BusinessOptions

__all__ = [
    "SIABusinessData",
    "SIAQuery",
    "SIAQuerySet",
    "SIAQuerySetRunnerConfig",
    "SIAQuerySetRunnerOptions",
]


class SIAQuerySet(StrEnum):
    """Supported query sets for the TAP query set runner."""

    # Must be kept in sync with the directories under data/siaquerysetrunner.
    DP02 = "dp02"
    DP2 = "dp2"


class SIAQuerySetRunnerOptions(BusinessOptions):
    """Options for SIAQuerySetRunner monkey business."""

    dataset: str = Field("dp02", title="Data set to query", examples=["dp02"])

    query_set: str = Field(
        SIAQuerySet.DP02,
        title="Query template set to use",
        examples=[SIAQuerySet.DP2],
    )


class SIAQuerySetRunnerConfig(BusinessConfig):
    """Configuration specialization for SIAQuerySetRunner."""

    type: Literal["SIAQuerySetRunner"] = Field(
        ..., title="Type of business to run"
    )

    options: SIAQuerySetRunnerOptions = Field(
        default_factory=SIAQuerySetRunnerOptions,
        title="Options for the monkey business",
    )


class SIAQuery(BaseModel):
    """The parameters of an SIA (v2) query."""

    ra: float
    dec: float
    radius: float
    time: list[float]

    @property
    def pos(self) -> tuple[float, float, float]:
        return self.ra, self.dec, self.radius

    def to_pyvo_sia_params(self) -> dict:
        """Return the query as a dictionary in a form that
        pyvo's SIA search expects it. We transform the time strings to
        astropy Time objects and then to datetime.

        Returns
        -------
        dict
            The query as a dictionary.
        """
        times = [Time(str(t), format="mjd").to_datetime() for t in self.time]
        return {"pos": self.pos, "time": times}

    @override
    def __str__(self) -> str:
        """Return a string representation of the query."""
        times = ", ".join([str(t) for t in self.time])
        return f"SIA parameters: pos={self.pos}, time=[{times}])"


class SIABusinessData(BusinessData):
    """Status of a running SIA business."""

    running_query: SIAQuery | None = Field(
        None,
        title="Currently running query",
        description="Will not be present if no query is being executed",
    )
