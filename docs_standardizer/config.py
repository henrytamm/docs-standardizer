"""Configuration loading and validation."""

import os
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_FILENAME = ".docs-standardizer.yml"
USER_CONFIG_DIR = Path.home() / ".docs-standardizer"
USER_CONFIG_FILE = USER_CONFIG_DIR / "config.yml"


def get_api_key() -> str | None:
    """Resolve API key from environment > user config > None.

    Priority:
    1. ANTHROPIC_API_KEY environment variable
    2. ~/.docs-standardizer/config.yml api_key field
    3. None (AI features disabled)
    """
    env_key = os.environ.get("ANTHROPIC_API_KEY")
    if env_key:
        return env_key

    if USER_CONFIG_FILE.exists():
        with open(USER_CONFIG_FILE) as f:
            user_config = yaml.safe_load(f) or {}
        return user_config.get("api_key")

    return None


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load project configuration from YAML file.

    Searches for .docs-standardizer.yml in the current directory
    and parent directories, or uses an explicit path.
    """
    if config_path and config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f) or {}

    # Walk up from cwd looking for config
    current = Path.cwd()
    while current != current.parent:
        candidate = current / DEFAULT_CONFIG_FILENAME
        if candidate.exists():
            with open(candidate) as f:
                return yaml.safe_load(f) or {}
        current = current.parent

    return get_default_config()


def get_default_config() -> dict[str, Any]:
    """Return sensible defaults when no config file is found."""
    return {
        "file_types": ["*.md", "*.xml", "*.rst"],
        "exclude": [
            "node_modules/**",
            ".git/**",
            "venv/**",
            "__pycache__/**",
        ],
        "rules": {
            "formatting": {"enabled": True},
            "voice": {"enabled": True},
            "metadata": {"enabled": True},
        },
        "ai": {
            "enabled": False,
            "model": "claude-sonnet-4-20250514",
            "confirm_before_fix": True,
            "max_files_per_run": 50,
        },
    }
