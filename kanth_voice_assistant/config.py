import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "").strip()
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini").strip()
    app_name: str = os.getenv("APP_NAME", "Kanth Voice Assistant").strip()
    app_url: str = os.getenv("APP_URL", "http://localhost:5000").strip()
    flask_secret_key: str = os.getenv("FLASK_SECRET_KEY", "dev-change-this-secret").strip()
    rate_limit_default: str = os.getenv("RATE_LIMIT_DEFAULT", "60 per minute").strip()
    rate_limit_ai: str = os.getenv("RATE_LIMIT_AI", "20 per minute").strip()
    rate_limit_weather: str = os.getenv("RATE_LIMIT_WEATHER", "30 per minute").strip()
    rate_limit_summary: str = os.getenv("RATE_LIMIT_SUMMARY", "15 per minute").strip()


settings = Settings()
