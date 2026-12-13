from functools import lru_cache
from pathlib import Path
from typing import Any
import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "VeriMeet"
    APP_ENV: str = "development"
    SECRET_KEY: str = "dev-only-secret-override-in-env-32bytes"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite+aiosqlite:///{(BACKEND_DIR / 'verimeet.db').as_posix()}"

    LLM_PROVIDER: str = "mock"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_LLM_MODEL: str = "gpt-4o-mini"

    EMBEDDING_PROVIDER: str = "auto"
    SENTENCE_TRANSFORMER_MODEL: str = "all-MiniLM-L6-v2"
    FOLLOWUP_SIMILARITY_THRESHOLD: float = 0.48

    STT_PROVIDER: str = "mock"
    WHISPER_MODEL_SIZE: str = "base"
    WHISPER_DEVICE: str = "cpu"
    WHISPER_COMPUTE_TYPE: str = "int8"
    OPENAI_STT_MODEL: str = "whisper-1"

    UPLOAD_DIR: str = str(BACKEND_DIR / "uploads")
    MAX_UPLOAD_MB: int = 200
    AUDIO_CHUNK_SECONDS: int = 600

    CONSENSUS_CONFIG_PATH: str = str(ROOT_DIR / "config" / "consensus_weights.yaml")
    PROMPTS_DIR: str = str(ROOT_DIR / "prompts")
    DATA_DIR: str = str(ROOT_DIR / "data")

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    return settings


@lru_cache
def load_consensus_config(path: str | None = None) -> dict[str, Any]:
    cfg_path = Path(path or get_settings().CONSENSUS_CONFIG_PATH)
    if not cfg_path.exists():
        return {
            "window_radius_segments": 4,
            "score_weights": {
                "distinct_agreeing_speakers": 0.30,
                "objection_resolution_ratio": 0.35,
                "speaker_participation_coverage": 0.20,
                "low_hedging_bonus": 0.15,
            },
            "thresholds": {
                "explicit_min_score": 75.0,
                "implicit_min_score": 52.0,
                "false_consensus_max_score": 48.0,
                "min_distinct_agreeing_for_explicit": 2,
            },
            "commitment_weights": {
                "explicit_owner": 25,
                "explicit_deadline": 25,
                "firm_modal_verb": 25,
                "owner_acceptance_in_transcript": 25,
                "soft_hedge_penalty": 20,
                "needs_clarification_threshold": 60,
            },
            "drift_thresholds": {
                "repeat_similarity": 0.86,
                "drift_similarity": 0.62,
                "zombie_min_occurrences": 2,
            },
        }
    with cfg_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
