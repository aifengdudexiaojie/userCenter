"""应用配置：从 .env 读取数据库地址、密钥与令牌有效期。

本文件职责：
    把环境变量收敛成强类型的 Settings 单例，业务代码只 import settings，不直接读环境变量。

数据流：
    上游：项目根目录的 .env（由 pydantic-settings 解析）。
    下游：app/db/session.py 取 DATABASE_URL / SQL_ECHO；
          app/core/security.py 取 SECRET_KEY 与令牌有效期。
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    ENV: str = "dev"
    SQL_ECHO: bool = False

    DATABASE_URL: str
    SECRET_KEY: str = "change-me-in-env"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()