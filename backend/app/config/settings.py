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

    # Optional LLM layer (Hindi + grounded explanations). Leave LLM_API_KEY empty to run template-only.
    # llm_provider: groq | gemini | openrouter. llm_model has no default on purpose: free-tier
    # model names change, so copy one from the provider's current free list.
    llm_provider: str = "groq"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_s: float = 8.0
    llm_daily_cap: int = 300
    llm_per_ip_per_min: int = 10
    llm_cache_size: int = 256

    # extra="ignore" so leftover env vars from the old deployment (SECRET_KEY, OPENAI_*) don't crash startup.
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")


settings = Settings()
