from pydantic_settings import BaseSettings, SettingsConfigDict


class OrnaSettings(BaseSettings):
    enabled: bool = True
    storage_namespace: str = "orna"
    sqlite_path: str = "data/orna.sqlite3"

    model_config = SettingsConfigDict(env_prefix="ORNA_", extra="ignore")


orna_settings = OrnaSettings()

