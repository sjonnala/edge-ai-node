"""Application settings loaded from `.env` via pydantic-settings.

Centralising config here means no module hardcodes URLs, device IDs or paths.
Phase modules call `get_settings()` and read only what they need.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Strongly-typed environment settings.

    Validated at startup so a missing or malformed env var fails loudly instead
    of breaking three layers down inside a phase module.
    """

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Phase 1 — LLM brain
    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "llama3:8b"
    ollama_fallback_model: str = "phi3:mini"
    ollama_timeout_seconds: int = 120

    # Phase 2 — Vision
    camera_backend: Literal["mock", "libcamera", "v4l2"] = "mock"
    camera_device: int = 0
    camera_resolution: str = "1280x720"
    camera_fps: int = 30
    hailo_hef_path: Path = Field(
        default=REPO_ROOT / "phase_2_vision_eyes/models/compiled/yolov8s.hef"
    )
    hailo_device_id: int = 0

    # Phase 3 — Orchestration / audio
    audio_input_backend: Literal["mock", "jabra", "default"] = "mock"
    audio_output_backend: Literal["mock", "jabra", "default"] = "mock"
    audio_sample_rate: int = 16000
    stt_model_size: str = "base.en"
    tts_voice: str = "en_US-amy-medium"

    # Phase 4 — Capstones
    quant_data_dir: Path = REPO_ROOT / "data/quant"
    quant_vector_store_path: Path = REPO_ROOT / "data/quant/vectorstore"
    pranascan_output_dir: Path = REPO_ROOT / "data/pranascan"

    # Observability
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["console", "json"] = "console"

    @property
    def camera_width(self) -> int:
        return int(self.camera_resolution.split("x")[0])

    @property
    def camera_height(self) -> int:
        return int(self.camera_resolution.split("x")[1])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor — call from anywhere, parsed once."""
    return Settings()
