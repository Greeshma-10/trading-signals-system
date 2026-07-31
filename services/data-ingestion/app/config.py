from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    newsapi_key: str = ""
    twelvedata_api_key: str = ""


settings = Settings()