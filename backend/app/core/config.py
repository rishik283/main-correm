from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI Financial Document Parser"
    mongo_uri: str = "mongodb://localhost:27017"
    database_name: str = "financial_parser"
    secret_key: str = "dev-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    cors_origins: str = "*"
    upload_dir: str = "./uploads"
    report_dir: str = "./reports"

    class Config:
        env_file = ".env"

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
