"""Configuration de l'application et limites des traitements."""

import json
import os
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Lit les paramètres de l'environnement et du fichier .env du dépôt."""

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    database_url: str = f"sqlite:///{(ROOT / 'data' / 'docuflow.sqlite').as_posix()}"
    storage_dir: Path = ROOT / "data" / "originals"
    redis_url: str = "redis://localhost:6379/0"
    queue_mode: Literal["local", "celery"] = "local"
    worker_concurrency: int = Field(1, ge=1, le=4)
    jwt_secret: str = ""
    admin_username: str = "admin"
    admin_password: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_mb: int = Field(25, ge=1, le=100)
    max_pages: int = Field(60, ge=1, le=300)
    max_pixels: int = Field(25_000_000, ge=1_000_000, le=40_000_000)
    ocr_languages: str = "fra+eng+ara"
    tesseract_cmd: str = ""
    ocr_provider: Literal["tesseract", "paddle"] = "tesseract"
    ocr_profile: Literal["speed", "quality"] = "speed"
    paddle_language: str = "en"
    paddle_speed_det_dir: str = ""
    paddle_speed_rec_dir: str = ""
    paddle_quality_det_dir: str = ""
    paddle_quality_rec_dir: str = ""
    layout_checkpoint: str = ""
    layout_labels: str = ""
    ollama_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:1.5b"
    embedding_model: str = "bge-m3"
    chroma_host: str = ""
    chroma_port: int = 8000
    evaluation_dir: Path = ROOT / "data" / "evaluation"
    mlflow_tracking_uri: str = ""
    sonar_host_url: str = ""
    sonar_token: str = ""
    sonar_project_key: str = "docuflow-ai"
    ragas_judge_model: str = "qwen2.5:1.5b"
    ai_timeout: float = Field(60, gt=0, le=300)
    context_chars: int = Field(16000, ge=2000, le=100000)
    similarity_threshold: float = Field(0.90, ge=0, le=1)
    baseline_seconds: int = Field(180, ge=0)
    private_mode: bool = True
    webhook_allowlist: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = True
    review_email: str = ""


@lru_cache
def base_settings() -> Settings:
    """Retourne la configuration d'environnement partagée par le processus."""
    return Settings()


def ai_overrides() -> dict:
    """Lit les réglages non secrets du volume commun."""
    path = base_settings().storage_dir.parent / "ai-settings.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def update_ai_overrides(values: dict):
    """Remplace atomiquement les réglages précédents."""
    folder = base_settings().storage_dir.parent
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as handle:
        json.dump(values, handle)
    try:
        os.replace(handle.name, folder / "ai-settings.json")
    finally:
        Path(handle.name).unlink(missing_ok=True)


def settings() -> Settings:
    """Combine l'environnement et les paramètres modifiables."""
    base = base_settings()
    overrides = ai_overrides()
    return base.model_copy(update=overrides) if overrides else base
