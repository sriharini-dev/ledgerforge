import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_FILE_PATH = PROJECT_ROOT_DIRECTORY / "ledgerforge.db"


class Settings(BaseSettings):
    app_name: str = "LedgerForge"
    app_env: str = "development"
    debug: bool = False
    database_url: str = f"sqlite:///{DEFAULT_DATABASE_FILE_PATH.as_posix()}"
    secret_key: str = os.getenv("SECRET_KEY", "temporary-dev-insecure-key-change-in-env")
    access_token_expire_minutes: int = 1440
    data_dir: str = str(PROJECT_ROOT_DIRECTORY / "data" / "csv")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def get_normalized_database_url(self) -> str:
        raw_url = self.database_url
        if raw_url.startswith("postgres://"):
            raw_url = raw_url.replace("postgres://", "postgresql://", 1)
        if "railway.net" in raw_url and "sslmode" not in raw_url:
            separator = "&" if "?" in raw_url else "?"
            raw_url = f"{raw_url}{separator}sslmode=require"
        return raw_url


settings = Settings()
