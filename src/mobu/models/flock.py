"""Models for a collection of monkeys."""

from datetime import datetime
from typing import Self

from pydantic import (
    AliasGenerator,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)
from pydantic.alias_generators import to_camel
from safir.pydantic import HumanTimedelta

from .business.business_config_type import BusinessConfigType
from .monkey import MonkeyData
from .user import User, UserSpec

__all__ = ["FlockConfig", "FlockData", "FlockSummary"]


class FlockConfig(BaseModel):
    """Configuration for a flock of monkeys.

    A flock must all share the same business and options, but may contain any
    number of individual monkeys, which will all run as different users.
    """

    model_config = ConfigDict(
        alias_generator=AliasGenerator(validation_alias=to_camel),
        extra="forbid",
        validate_by_name=True,
    )

    name: str = Field(..., title="Name of the flock", examples=["autostart"])

    count: int = Field(
        ...,
        title="How many monkeys to run",
        description=(
            "The total number of monkeys to run, split as evenly as possible"
            " among all replicas of this Mobu StatefulSet. If this value is"
            " 100, and there are 4 replicas, then each replica will run 25"
            " monkeys."
        ),
        examples=[100],
    )

    start_batch_size: int | None = Field(
        None,
        title="Start batch size",
        description=(
            "The number of monkeys to start in each batch. If not provided,"
            " all monkeys will be started at the same time. This is the total"
            " number of monkeys to start concurrently across all replicas, so"
            " if there are multiple replicas, each replica will only start a"
            " fraction of this batch."
        ),
    )

    start_batch_wait: HumanTimedelta | None = Field(
        None,
        title="Start batch wait",
        description=(
            "The amount of time to wait before starting each batch of monkeys."
            " Must be provided if start_batch_size is provided."
        ),
    )

    users: list[User] | None = Field(
        None,
        title="Explicit list of users to run as",
        description=(
            "Run as the specific list of users. If specified, the length of"
            " the list must equal the count of monkeys to run. Specify either"
            " this or user_spec but not both."
        ),
    )

    user_spec: UserSpec | None = Field(
        None,
        title="Specification to generate users",
        description="Specify either this or users but not both",
    )

    scopes: list[str] = Field(
        ...,
        title="Token scopes",
        description="Must include all scopes required to run the business",
        examples=[["exec:notebook", "read:tap"]],
    )

    business: BusinessConfigType = Field(
        ..., title="Business to run", discriminator="type"
    )

    @model_validator(mode="after")
    def _validate(self) -> Self:
        if not self.users and not self.user_spec:
            raise ValueError("one of users or user_spec must be provided")
        if self.users and self.user_spec:
            raise ValueError("both users and user_spec provided")
        if self.count and self.users and len(self.users) != self.count:
            raise ValueError(f"users list must contain {self.count} elements")
        if self.start_batch_size and not self.start_batch_wait:
            raise ValueError(
                "start_batch_wait must be given if start_batch_size is given"
            )
        return self


class FlockData(BaseModel):
    """Information about a running flock."""

    name: str = Field(..., title="Name of the flock", examples=["autostart"])

    config: FlockConfig = Field(..., title="Configuration for the flock")

    monkeys: list[MonkeyData] = Field(..., title="Monkeys of the flock")


class FlockSummary(BaseModel):
    """Summary statistics about a running flock."""

    name: str = Field(..., title="Name of the flock", examples=["autostart"])

    business: str = Field(
        ...,
        title="Name of the business the flock is running",
        examples=["NotebookRunnerCounting"],
    )

    start_time: datetime | None = Field(
        ...,
        title="When the flock was started",
        description="Will be null if the flock hasn't started",
        examples=["2021-07-21T19:43:40.446072+00:00"],
    )

    monkey_count: int = Field(
        ..., title="Number of monkeys in the flock", examples=[5]
    )

    success_count: int = Field(
        ..., title="Total number of monkey successes in flock", examples=[455]
    )

    failure_count: int = Field(
        ..., title="Total number of monkey failures in flock", examples=[4]
    )
