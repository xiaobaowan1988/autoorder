from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    anthropic_api_key: str = ""
    database_url: str = "sqlite+aiosqlite:///./autoorder.db"

    # Agent configuration
    agent_model: str = "claude-sonnet-4-20250514"
    agent_max_iterations: int = 10
    agent_max_tokens: int = 4096

    # API configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    model_config = {"env_prefix": "AUTOORDER_", "env_file": ".env"}


settings = Settings()
