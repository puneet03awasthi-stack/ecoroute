from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "EcoRoute"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/ecoroute"

    # OSRM (free public demo server)
    OSRM_BASE_URL: str = "http://router.project-osrm.org"

    # ML
    ML_MODELS_DIR: str = "ml_models_store"
    DEFAULT_ROAD_CIRCUITY_FACTOR: float = 1.3

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    class Config:
        env_file = ".env"


settings = Settings()
