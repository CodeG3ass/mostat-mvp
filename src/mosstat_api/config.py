from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Mosstat API"
    app_version: str = "0.2.0"
    debug: bool = False
    database_url: str = "sqlite:///./mosstat.db"
    raw_data_dir: Path = Path("data/raw")
    static_dir: Path = Path(__file__).parent / "static"
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
