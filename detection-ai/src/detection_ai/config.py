from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Backend connection
    backend_url: str = ""
    backend_api_key: str = ""

    # Session
    session_id: str = ""

    # Model
    cv_model_path: str = str(Path(__file__).parent.parent.parent.parent / "model_checkpoints" / "best.pt")

    # Detection thresholds
    conf_thresh: float = 0.65
    ear_thresh: float = 0.20

    # PERCLOS sliding window
    perclos_window_sec: int = 60
    drowsy_ratio_thresh: float = 0.15

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
