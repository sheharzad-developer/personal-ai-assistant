from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The backend/ folder, where .env lives, whichever folder the app is started from.
BACKEND_DIR = Path(__file__).resolve().parents[2]

GOOGLE_DEFAULT_SCOPES = [
    "openid",
    "email",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/calendar.events",
]


class Settings(BaseSettings):
    """App settings, read from environment variables or backend/.env.

    Each field maps to an upper-case variable: database_url <- DATABASE_URL.
    A real environment variable wins over the same name in .env.
    """

    # extra="ignore": .env may hold variables for other parts of the project.
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str

    # Sign-in tokens (JWT).
    jwt_secret_key: str
    access_token_expire_minutes: int = 60 * 24

    # The React app: allowed to call the API from the browser, and where users
    # land after connecting Google.
    frontend_url: str = "http://localhost:5173"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Google account connection. Optional: the rest of the app works without it.
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str = "http://localhost:8000/api/google/callback"
    google_scopes: list[str] = GOOGLE_DEFAULT_SCOPES
    # Fernet key that encrypts stored Google tokens.
    token_encryption_key: str | None = None

    # Logging: DEBUG, INFO, WARNING or ERROR. Request bodies, headers and query strings are never logged.
    log_level: str = "INFO"

    # Requests allowed per client per minute. Counted in memory, per server process.
    rate_limit_enabled: bool = True
    login_rate_limit: int = 10  # per IP address
    register_rate_limit: int = 5  # per IP address
    chat_rate_limit: int = 30  # per signed-in user

    @property
    def google_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret and self.token_encryption_key)


settings = Settings()
