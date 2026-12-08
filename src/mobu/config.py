"""Configuration definition."""

from __future__ import annotations

from textwrap import dedent
from typing import Annotated, Any, Literal

from pydantic import (
    AliasGenerator,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    model_validator,
)
from pydantic.alias_generators import to_camel
from pydantic_settings import SettingsConfigDict
from safir.logging import LogLevel, Profile
from safir.metrics import MetricsConfiguration, metrics_configuration_factory
from safir.pydantic import HumanTimedelta, YamlBaseSettings

from .models.flock import FlockConfig
from .models.user import User

type GitHubRepo = Annotated[
    str, Field(pattern=r"^[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+$")
]
"""Type alias for a GitHub fully-qualified repo name."""

__all__ = [
    "Config",
    "GitHubCiAppConfig",
    "GitHubRefreshAppConfig",
    "GitHubRepo",
]


class GitHubCiAppConfig(BaseModel):
    """Configuration for GitHub CI app functionality if it is enabled."""

    model_config = ConfigDict(
        alias_generator=AliasGenerator(validation_alias=to_camel),
        extra="forbid",
        validate_by_name=True,
    )

    id: int = Field(
        ...,
        title="Github CI app id",
        description=(
            "Found on the GitHub app's settings page (NOT the installation"
            " configuration page). For example:"
            " https://github.com/organizations/lsst-sqre/settings/apps/mobu-ci-data-dev-lsst-cloud"
        ),
        examples=[123456],
    )

    private_key: str = Field(
        ...,
        title="Github CI app private key",
        description=(
            "Generated when the GitHub app was set up. This should NOT be"
            " base64 enocded, and will contain newlines. You can find this"
            " in 1Password; check the Phalanx mobu values for more details."
        ),
        examples=[
            dedent("""
            -----BEGIN RSA PRIVATE KEY-----
            abc123MeowMeow456abc123MeowMeow456abc123MeowMeow456abc123MeowMeo
            abc123MeowMeow456abc123MeowMeow456abc123MeowMeow456abc123MeowMeo
            abc123MeowMeow456abc123MeowMeow456abc123MeowMeow456abc123MeowMeo
            etc, etc
            -----END RSA PRIVATE KEY-----
        """)
        ],
    )

    webhook_secret: str = Field(
        ...,
        title="Github CI app webhook secret",
        description=(
            "Generated when the GitHub app was set up. You can find this"
            " in 1Password; check the Phalanx mobu values for more details."
        ),
    )

    users: list[User] = Field(
        ...,
        title="Environment users for CI jobs to run as.",
        description=(
            "Must be prefixed with 'bot-', like all mobu users. In "
            " environments without Firestore, users have to be provisioned"
            " by environment admins, and their usernames, uids, and guids must"
            " be specified here. In environments with firestore, only "
            " usernames need to be specified, but you still need to explicitly"
            " specify as many users as needed to get the amount of concurrency"
            " that you want."
        ),
    )

    scopes: list[str] = Field(
        ...,
        title="Gafaelfawr Scopes",
        description=(
            "A list of Gafaelfawr scopes that will be granted to the"
            " user when running notebooks for a GitHub CI app check."
        ),
    )

    accepted_github_repos: Annotated[
        list[GitHubRepo],
        Field(
            title="Allowed GitHub repositories.",
            description=(
                "Any webhook payload request from a repository that is not in"
                " this list will get a 403 response. These must be fully"
                " qualified repository names, like owner/repo."
            ),
        ),
    ] = []


class GitHubRefreshAppConfig(BaseModel):
    """Configuration for GitHub refresh app functionality."""

    model_config = ConfigDict(
        alias_generator=AliasGenerator(validation_alias=to_camel),
        extra="forbid",
        validate_by_name=True,
    )

    webhook_secret: str = Field(
        ...,
        title="Github refresh app webhook secret",
        description=(
            "Generated when the GitHub app was set up. You can find this"
            " in 1Password; check the Phalanx mobu values for more details."
        ),
    )

    accepted_github_repos: Annotated[
        list[GitHubRepo],
        Field(
            title="Allowed GitHub repositories.",
            description=(
                "Any webhook payload request from a repository that is not in"
                " this list will get a 403 response. These must be fully"
                " qualified repository names, like owner/repo."
            ),
        ),
    ] = []


class Config(YamlBaseSettings):
    """Configuration for mobu."""

    model_config = SettingsConfigDict(
        env_nested_delimiter="__", env_prefix="MOBU_"
    )

    alert_hook: SecretStr | None = Field(
        None,
        title="Slack alert webhook URL",
        description="Slack incoming webhook to which to send alerts",
        examples=["https://slack.example.com/ADFAW1452DAF41/"],
    )

    autostart: list[FlockConfig] = Field(
        default=[],
        title="Autostart config",
        description=(
            "Configuration of flocks of monkeys that will run businesses"
            " repeatedly as long as Mobu is running."
        ),
    )

    gafaelfawr_token: str = Field(
        ...,
        title="Gafaelfawr admin token",
        description=(
            "This token is used to make an admin API call to Gafaelfawr to"
            " get a token for the user"
        ),
        examples=["gt-vilSCi1ifK_MyuaQgMD2dQ.d6SIJhowv5Hs3GvujOyUig"],
    )

    gafaelfawr_timeout: HumanTimedelta | None = Field(
        None,
        title="Gafaelfawr client timeout",
        description=(
            "The time to set for all HTTPX2 timeouts. If this None, then the"
            " timeouts will be set to the default timeouts from the Safir"
            " http client dependency."
        ),
        examples=["3m", 45, "45", "1.4s"],
    )

    github_ci_app: GitHubCiAppConfig | None = Field(
        None,
        title="GitHub CI app config",
        description=("Configuration for GitHub CI app functionality"),
    )

    github_refresh_app: GitHubRefreshAppConfig | None = Field(
        None,
        title="GitHub refresh app config",
        description=("Configuration for GitHub refresh app functionality"),
    )

    log_level: LogLevel = Field(
        LogLevel.INFO,
        title="Log level of the application's logger",
    )

    log_monkeys_to_file: bool = Field(
        True,
        title="Log monkey messages to a file",
        description=(
            "Log monkey messages to a file instead of doing whatever the"
            " normal global logger does"
        ),
    )

    log_profile: Profile = Field(
        Profile.development,
        title="Application logging profile",
    )

    metrics: MetricsConfiguration = Field(
        default_factory=metrics_configuration_factory,
        title="Metrics configuration",
    )

    name: str = Field(
        "mobu",
        title="Name of application",
        description="Doubles as the root HTTP endpoint path.",
    )

    path_prefix: str = Field(
        "/mobu",
        title="URL prefix for application API",
    )

    replica_count: int = Field(
        ...,
        title="Replica count",
        description=(
            "The number of instances of that this StatefulSet will be running."
            " If this is more than one, then only user_spec user definitions"
            " will be allowed."
        ),
    )

    replica_index: int = Field(
        ...,
        title="Replica index",
        description=(
            "Mobu is deployed as a StatefulSet. Every replica is assigned an"
            " integer index, starting with 0 and counting up. This value is"
            " this instance's assigned index."
        ),
    )

    sentry_dsn: str | None = Field(
        None,
        title="Sentry DSN",
        description="The Sentry DSN: https://docs.sentry.io/platforms/python/#configure",
        examples=[
            "https://foo@bar.ingest.us.sentry.io/123456",
        ],
    )

    sentry_environment: str = Field(
        ...,
        title="Sentry environment",
        description=(
            "The Sentry environment: https://docs.sentry.io/concepts/key-terms/environments/"
        ),
    )

    sentry_traces_sample_config: float | Literal["errors"] = Field(
        0,
        title="Sentry traces sample config",
        description=(
            "Set the Sentry sampling strategy for traces. If this is a float,"
            " it will be passed as the traces_sample_rate: https://docs.sentry.io/platforms/python/sampling/#configuring-the-transaction-sample-rate"
            ' If this is set to "errors", then all transactions during which'
            " an error occurred will be sent."
        ),
        examples=[0, 0.5, "errors"],
    )

    slack_alerts: bool = Field(
        False,
        title="Enable Slack alerts",
        description=(
            "Whether to enable Slack alerts. If true, ``alert_hook`` must"
            " also be set."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _validate_optional(cls, data: Any) -> Any:
        """Remove unconfigured sub-models.

        Due to how the Helm :file:`values.yaml` file is documented, optional
        components may be partially configured even when disabled. Delete
        optional settings before validation if they are disabled so that
        Pydantic validation isn't confused by the partial configuration.
        Handle both the camel-case and the snake-case versions.
        """
        if not isinstance(data, dict):
            return data
        for key, needed in (("githubCiApp", "id"), ("github_ci_app", "id")):
            if data.get(key) is not None and not data[key].get(needed):
                del data[key]
        return data
