import os
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings loaded from environment variables (.env)."""

    def __init__(self) -> None:
        raw_database_url = os.environ.get(
            "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/catprep"
        )
        # Pin the driver to psycopg2 (the driver installed via requirements.txt) so a bare
        # "postgresql://" URL doesn't get resolved against a different default dialect.
        if raw_database_url.startswith("postgresql://"):
            raw_database_url = raw_database_url.replace(
                "postgresql://", "postgresql+psycopg2://", 1
            )
        self.database_url: str = raw_database_url

        gemini_api_keys_raw = os.environ.get("GEMINI_API_KEYS")
        if not gemini_api_keys_raw:
            raise ValueError(
                "GEMINI_API_KEYS environment variable is required (comma-separated list of "
                "Google Gemini API keys)."
            )
        self.gemini_api_keys: List[str] = [
            key.strip() for key in gemini_api_keys_raw.split(",") if key.strip()
        ]
        if not self.gemini_api_keys:
            raise ValueError("GEMINI_API_KEYS is set but contains no usable keys.")

        secret_key = os.environ.get("SECRET_KEY")
        if not secret_key:
            raise ValueError("SECRET_KEY environment variable is required.")
        self.secret_key: str = secret_key

        # Optional integrations. These used to be required at import time,
        # which meant the whole service refused to boot without a Brevo
        # account and a Google OAuth client — even for a deployment that only
        # needs password login and mock tests. They are now checked at the
        # point of use, so a partial deployment runs and the two features that
        # depend on them fail with a clear message instead.
        self.brevo_api_key: str = os.environ.get("BREVO_API_KEY", "")
        self.brevo_sender_email: str = os.environ.get("BREVO_SENDER_EMAIL", "")
        self.brevo_sender_name: str = os.environ.get("BREVO_SENDER_NAME", "CAT Prep Platform")
        self.google_client_id: str = os.environ.get("GOOGLE_CLIENT_ID", "")

        # /auth/dev-login mints a token for a fixed user with no password.
        # That is fine on a laptop and an authentication bypass anywhere else,
        # so it is off unless explicitly switched on.
        self.enable_dev_login: bool = (
            os.environ.get("ENABLE_DEV_LOGIN", "false").strip().lower() == "true"
        )

        self.jwt_algorithm: str = os.environ.get("JWT_ALGORITHM", "HS256")
        self.jwt_expire_minutes: int = int(os.environ.get("JWT_EXPIRE_MINUTES", "1440"))
        self.frontend_origin: str = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")
        self.backend_url: str = os.environ.get("BACKEND_URL", "http://localhost:8000")

        self.langfuse_public_key: Optional[str] = os.environ.get("LANGFUSE_PUBLIC_KEY")
        self.langfuse_secret_key: Optional[str] = os.environ.get("LANGFUSE_SECRET_KEY")
        self.langfuse_host: str = os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com")
        self.rate_limit_default: str = os.environ.get("RATE_LIMIT_DEFAULT", "60/minute")
        self.rate_limit_storage_uri: str = os.environ.get("RATE_LIMIT_STORAGE_URI", "memory://")

    @property
    def email_configured(self) -> bool:
        return bool(self.brevo_api_key and self.brevo_sender_email)

    @property
    def google_sign_in_configured(self) -> bool:
        return bool(self.google_client_id)


settings = Settings()
