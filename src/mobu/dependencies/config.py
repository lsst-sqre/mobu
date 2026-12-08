"""Config dependency."""

from safir.dependencies.config import ConfigDependency

from ..config import Config
from ..constants import CONFIGURATION_PATH

config_dependency = ConfigDependency(
    Config, CONFIGURATION_PATH, "MOBU_CONFIG_PATH"
)
"""The dependency that will return the global configuration."""

__all__ = [
    "config_dependency",
]
