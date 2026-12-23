"""Runtime configuration and API key state for OfficeVision AI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

EngineMode = Literal["auto", "controlnet", "gemini", "openai", "replicate", "huggingface", "local"]

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
RENDERS_DIR = DATA_DIR / "renders"
DB_PATH = DATA_DIR / "officevision.db"
RUNTIME_SECRETS_PATH = DATA_DIR / ".runtime_settings.json"


def _load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(PROJECT_ROOT / ".env")


def _normalize_engine(value: str) -> EngineMode:
    cleaned = value.strip().lower()
    if cleaned in ("auto", "controlnet", "gemini", "openai", "replicate", "huggingface", "local"):
        return cleaned  # type: ignore[return-value]
    return "auto"


@dataclass
class AppSettings:
    """Mutable runtime settings initialized from env vars and persisted runtime JSON."""

    gemini_api_key: str = field(
        default_factory=lambda: (
            os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GOOGLE_API_KEY", "").strip()
        )
    )
    gemini_image_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image").strip()
    )
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", "").strip())
    openai_image_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1").strip()
    )
    replicate_api_token: str = field(
        default_factory=lambda: os.getenv("REPLICATE_API_TOKEN", "").strip()
    )
    replicate_model: str = field(
        default_factory=lambda: os.getenv(
            "REPLICATE_MODEL",
            "jagilley/controlnet-scribble:435061a1b5a4c1e26740464bf786efdfa9cb3a3ac488595a2de23e143fdb0117",
        ).strip()
    )
    hf_token: str = field(
        default_factory=lambda: (
            os.getenv("HF_TOKEN", "").strip()
            or os.getenv("HUGGINGFACEHUB_API_TOKEN", "").strip()
        )
    )
    hf_image_model: str = field(
        default_factory=lambda: os.getenv("HF_IMAGE_MODEL", "lllyasviel/sd-controlnet-scribble").strip()
    )
    default_engine: EngineMode = field(
        default_factory=lambda: _normalize_engine(os.getenv("DEFAULT_ENGINE", "auto"))
    )
    pix2pix_checkpoint_path: str = field(
        default_factory=lambda: os.getenv("PIX2PIX_CHECKPOINT_PATH", "").strip()
    )

    def ensure_dirs(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    def load_runtime_settings(self) -> None:
        if not RUNTIME_SECRETS_PATH.is_file():
            return
        try:
            data = json.loads(RUNTIME_SECRETS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return
        for key in (
            "gemini_api_key",
            "gemini_image_model",
            "openai_api_key",
            "openai_image_model",
            "replicate_api_token",
            "replicate_model",
            "hf_token",
            "hf_image_model",
            "pix2pix_checkpoint_path",
        ):
            val = data.get(key)
            if isinstance(val, str) and val.strip() and not getattr(self, key):
                setattr(self, key, val.strip())
        if isinstance(data.get("default_engine"), str):
            self.default_engine = _normalize_engine(data["default_engine"])

    def save_runtime_settings(self) -> None:
        self.ensure_dirs()
        payload = {
            "default_engine": self.default_engine,
            "gemini_api_key": self.gemini_api_key,
            "gemini_image_model": self.gemini_image_model,
            "openai_api_key": self.openai_api_key,
            "openai_image_model": self.openai_image_model,
            "replicate_api_token": self.replicate_api_token,
            "replicate_model": self.replicate_model,
            "hf_token": self.hf_token,
            "hf_image_model": self.hf_image_model,
            "pix2pix_checkpoint_path": self.pix2pix_checkpoint_path,
        }
        RUNTIME_SECRETS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


settings = AppSettings()
settings.ensure_dirs()
settings.load_runtime_settings()
