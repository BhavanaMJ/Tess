from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_DB_PATH = str(
    Path(__file__).resolve().parent.parent.parent / "data" / "piggy.sqlite3"
)


class PiggySettings(BaseSettings):
    enabled: bool = True
    default_currency: str = "INR"
    default_locale: str = "en-IN"
    decimal_places: int = 2
    sqlite_db_path: str = _DEFAULT_DB_PATH
    storage_namespace: str = "piggy"

    model_config = SettingsConfigDict(env_prefix="PIGGY_", extra="ignore")


piggy_settings = PiggySettings()

