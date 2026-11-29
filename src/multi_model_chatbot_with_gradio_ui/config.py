"""Application configuration loaded from the environment.

Settings come from environment variables or a ``.env`` file in the working
directory, and are validated with pydantic. ``load_config`` reports problems
as an ``Error`` value instead of raising.
"""
from expression import Error, Ok, Result
from pydantic import Field, ValidationError, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration loaded from environment variables or ``.env``.

    Attributes:
        anthropic_api_key: Read from ``ANTHROPIC_API_KEY``; must start with ``sk-ant``.
        gemini_api_key: Read from ``GEMINI_API_KEY``; must start with ``AQ``.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_file_encoding="utf-8")
    anthropic_api_key: SecretStr = Field(description="API key for Anthropic", pattern=r"^sk-ant.*$")
    gemini_api_key: SecretStr = Field(description="API key for Gemini", pattern=r"^AQ.*$")


def load_config() -> Result[Config, str]:
    """Load configuration from the environment or the ``.env`` file.

    Returns:
        ``Ok`` with the loaded ``Config``, or ``Error`` describing a missing
        or malformed ``ANTHROPIC_API_KEY`` / ``GEMINI_API_KEY``.
    """
    try:
        return Ok(Config())  # pyright: ignore[reportCallIssue]
    except ValidationError as e:
        return Error(f"Invalid configuration:\n{e}")