from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: PostgresDsn
    threshold: float = Field(default=0.7, ge=-1, le=1, allow_inf_nan=False)
    frontend_origin: str = "http://localhost:5173"


settings = Settings()
