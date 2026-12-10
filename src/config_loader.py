import os
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "config.yaml"


@lru_cache(maxsize=1)
def load_config() -> dict:
    """Read config/config.yaml once and return it as a dictionary."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_env(name: str, default: str | None = None) -> str:
    """Return an environment variable, or raise a clear error if it is missing.

    Secrets and endpoints come from .env locally and from the Azure Web App
    'Environment variables' blade in the cloud.
    """
    value = os.getenv(name, default)
    if not value:
        raise EnvironmentError(
            f"Missing environment variable '{name}'. "
            "Add it to your .env file (local) or to the Web App's "
            "Environment variables (Azure). See .env.example."
        )
    return value


def get_azure_openai_api_version() -> str:
    """API version from the env var if set, otherwise from config.yaml."""
    return os.getenv("AZURE_OPENAI_API_VERSION") or load_config()["azure_openai"]["api_version"]
