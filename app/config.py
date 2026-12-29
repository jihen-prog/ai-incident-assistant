"""Environment-only configuration; no paid service is enabled by default."""

from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configure provider, retrieval, limits, and optional HTTP authentication."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    analysis_mode: Literal["demo", "openai"] = "demo"
    retrieval_mode: Literal["lexical", "semantic"] = "lexical"
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    provider_timeout: float = Field(default=20, gt=0, le=60)
    max_output_tokens: int = Field(default=1200, ge=256, le=4000)
    api_key: SecretStr | None = None
    requests_per_minute: int = Field(default=15, ge=1, le=120)

    @model_validator(mode="after")
    def ensure_credentials(self):
        """Prevent accidental paid calls or unauthenticated hosted-model access."""
        if self.analysis_mode == "openai" or self.retrieval_mode == "semantic":
            if not self.openai_api_key or not self.openai_api_key.get_secret_value().strip():
                raise ValueError("OPENAI_API_KEY is required for hosted features")
            if not self.api_key or not self.api_key.get_secret_value().strip():
                raise ValueError("API_KEY is required for hosted features")
        return self
