"""
PropertyIQ Configuration

Loads settings from environment variables with sensible defaults.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # API Keys
    fred_api_key: str = ""
    google_maps_api_key: str = ""

    # Database
    database_url: str = "sqlite:///./data/propertyiq.db"

    # Payment
    paypal_client_id: str = ""
    paypal_client_secret: str = ""
    paypal_mode: str = "sandbox"

    # App Settings
    debug: bool = True
    app_env: str = "development"
    report_price: float = 15.00

    # Rate Limiting
    api_rate_limit_per_day: int = 1000

    # Data Source URLs
    sf_permits_api: str = "https://data.sfgov.org/resource/i98e-djp9.json"
    sf_crime_api: str = "https://data.sfgov.org/resource/wg3w-h783.json"
    sf_business_api: str = "https://data.sfgov.org/resource/g8m3-pdis.json"
    census_api: str = "https://api.census.gov/data/2022/acs/acs5"
    fred_api: str = "https://api.stlouisfed.org/fred/series/observations"

    # Scoring Weights
    weight_infrastructure: float = 0.40
    weight_safety: float = 0.35
    weight_economic: float = 0.25

    # Search Radii (in meters)
    permits_radius: int = 805  # 0.5 miles
    crime_radius: int = 402    # 0.25 miles
    business_radius: int = 805 # 0.5 miles

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
