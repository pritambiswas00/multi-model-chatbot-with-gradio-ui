"""Application configuration loaded from the environment.

Settings come from environment variables or a ``.env`` file in the working
directory, and are validated with pydantic. ``load_config`` reports problems
as an ``Error`` value instead of raising.
"""
from expression import Error, Ok, Result
from pydantic import Field, ValidationError, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration loaded from environment variables or ``.env``.

    Attributes:
        anthropic_api_key: Read from ``ANTHROPIC_API_KEY``; must start with ``sk-ant``.
        gemini_api_key: Read from ``GEMINI_API_KEY``; must start with ``AQ``.
    """

    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_file_encoding="utf-8", hide_input_in_errors=True
    )
    anthropic_api_key: SecretStr = Field(description="API key for Anthropic")
    gemini_api_key: SecretStr = Field(description="API key for Gemini")

    @field_validator("anthropic_api_key")
    @classmethod
    def _check_anthropic_prefix(cls, key: SecretStr) -> SecretStr:
        """Reject keys that don't start with ``sk-ant``."""
        if not key.get_secret_value().startswith("sk-ant"):
            raise ValueError("must start with 'sk-ant'")
        return key

    @field_validator("gemini_api_key")
    @classmethod
    def _check_gemini_prefix(cls, key: SecretStr) -> SecretStr:
        """Reject keys that don't start with ``AQ``."""
        if not key.get_secret_value().startswith("AQ"):
            raise ValueError("must start with 'AQ'")
        return key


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