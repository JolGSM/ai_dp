from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 운영 배포 시 .env 또는 환경변수로 전부 주입 (하드코딩 금지)
    jwt_secret_key: str = "dev-secret-key"          # 백엔드 레포와 동일 값 공유

    llm_model: str = "ollama/exaone3.5:7.8b"        # provider/model 형식
    llm_api_key: str | None = None                  # API 키가 필요한 provider용
    llm_base_url: str | None = None                 # Ollama 등 로컬 서버용

    class Config:
        env_file = ".env"


settings = Settings()
