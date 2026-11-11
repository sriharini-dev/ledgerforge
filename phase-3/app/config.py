from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_FILE_PATH = PROJECT_ROOT_DIRECTORY / "ledgerforge.db"


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{DEFAULT_DATABASE_FILE_PATH.as_posix()}"
    data_dir: str = "../03_Data/csv"
    secret_key: str = "dev-only-change-me"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    secret_key: str = "ledgerforge-super-secret-key-task-13-jwt-signing-2026"
    access_token_expire_minutes: int = 30


settings = Settings()
