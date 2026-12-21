from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LegalGPT API"
    database_url: str = "sqlite:///./legal_gpt.db"

    # Required: no default, so the app refuses to start without a real secret.
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    google_client_id: str = ""

    # Comma-separated list of extra allowed origins (Vercel previews and localhost are
    # already covered by the regex in main.py).
    cors_origins: str = ""

    # extra="ignore" so leftover env vars from the old deployment (SECRET_KEY, OPENAI_*) don't crash startup.
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")


settings = Settings()
