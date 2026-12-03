from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    apify_token: str = ""
    groq_api_key: str = ""
    groq_model: str = ""
    match_threshold: float = 0.3
    max_daily_offers: int = 50
    pais: str = "co"
    output_dir: str = "output"
    applied_file: str = "applied.json"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

settings = Settings()