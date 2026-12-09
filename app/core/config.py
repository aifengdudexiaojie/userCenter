
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录：D:\project\userCenter
BASE_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
