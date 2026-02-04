import secrets
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
        case_sensitive=False,
    )

    storage_path: Path = Path("./storage")
    secret_key: str = secrets.token_hex(32)  # Auto-generate if not provided
    db_path: Path = Path("./storage/users.db")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.storage_path.is_absolute():
            self.storage_path = Path.cwd() / self.storage_path
        if not self.db_path.is_absolute():
            self.db_path = Path.cwd() / self.db_path
