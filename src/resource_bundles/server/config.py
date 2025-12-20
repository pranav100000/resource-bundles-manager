from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
        case_sensitive=False,
    )

    storage_path: Path = Path("./storage")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.storage_path.is_absolute():
            self.storage_path = Path.cwd() / self.storage_path
