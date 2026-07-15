from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "exaone3.5:7.8b"
    ollama_timeout_sec: int = 120

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"

    port: int = 8011

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
