from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://plantwater:plantwater@db:5432/plantwater"
    garden_lat: float = 52.3676
    garden_lon: float = 4.9041
    ntfy_topic: str = "plant-watering-notifier"
    ntfy_server: str = "https://ntfy.sh"
    openplantbook_client_id: str = ""
    openplantbook_client_secret: str = ""
    secret_key: str = "change_me"
    domain: str = "garden.toxic-ostrich.nl"
    default_threshold_mm: float = 5.0
    notification_hour: int = 16
    catchup_hour: int = 8
    timezone: str = "Europe/Amsterdam"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
