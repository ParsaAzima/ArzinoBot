from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    refresh_interval: int = int(os.getenv("REFRESH_INTERVAL", os.getenv("CACHE_TTL", "600")))
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "15"))
    api_url: str = os.getenv("API_URL", "https://nerkhara.com/api/v1/latest.json")
    telegram_api_base_url: str = os.getenv("TELEGRAM_API_BASE_URL", "https://api.telegram.org")

    def __post_init__(self) -> None:
        if self.refresh_interval <= 0:
            raise ValueError("REFRESH_INTERVAL must be greater than zero.")

settings = Settings()
