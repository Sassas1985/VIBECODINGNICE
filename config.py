from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Telegram
    telegram_bot_token: str

    # OpenRouter — text
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_api_key_text: str
    default_text_model: str = "anthropic/claude-3.5-sonnet"

    # OpenRouter — images
    openrouter_api_key_image: str
    default_image_model: str = "black-forest-labs/flux-pro"
    fallback_image_model: str = "stabilityai/stable-diffusion-3"

    # App
    log_level: str = "INFO"
    max_concurrent_tasks: int = 5
    db_path: str = "data/vibemaster.db"
    knowledge_base_path: str = "data/claude_knowledge.json"

    # Webhook (optional, Railway)
    webhook_enabled: bool = False
    webhook_url: str = ""
    webhook_path: str = "/webhook"
    web_server_host: str = "0.0.0.0"
    web_server_port: int = 8080

    # Throttling
    throttle_rate: float = 0.5
    throttle_burst: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
