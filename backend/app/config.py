import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = os.environ.get("DATABASE_URL", "")
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Stock Market Prediction"

    class Config:
        env_file = ".env"

settings = Settings() 