from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 운영 배포 시 .env 또는 환경변수로 전부 주입 (하드코딩 금지)
    jwt_secret_key: str = "dev-secret-key"          # 백엔드 레포와 동일 값 공유

    llm_provider: str = "ollama"                    # ollama | anthropic
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "exaone3.5:7.8b"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5"

    class Config:
        env_file = ".env"


settings = Settings()
