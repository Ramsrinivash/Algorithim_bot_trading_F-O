from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    SMARTAPI_API_KEY: str = Field(default="")
    SMARTAPI_CLIENT_ID: str = Field(default="")
    SMARTAPI_PIN: str = Field(default="")
    SMARTAPI_TOTP_SECRET: str = Field(default="")
    DATABASE_URL: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/trading_bot"
    )
    MODE: Literal["analysis", "paper"] = Field(default="paper")
    TIMEZONE: str = Field(default="Asia/Kolkata")


settings = Settings()
