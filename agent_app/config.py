from __future__ import annotations

import json
import os
from dataclasses import dataclass


@dataclass
class AppConfig:
    storage_dir: str = ".agent_data"
    vector_enabled: bool = True
    top_k: int = 5
    review_batch_size: int = 5
    log_level: str = "INFO"


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config(config_path: str | None = None) -> AppConfig:
    config = AppConfig()
    if config_path:
        with open(config_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        config = AppConfig(
            storage_dir=payload.get("storage_dir", config.storage_dir),
            vector_enabled=payload.get("vector_enabled", config.vector_enabled),
            top_k=payload.get("top_k", config.top_k),
            review_batch_size=payload.get("review_batch_size", config.review_batch_size),
            log_level=payload.get("log_level", config.log_level),
        )

    if "AGENT_STORAGE_DIR" in os.environ:
        config.storage_dir = os.environ["AGENT_STORAGE_DIR"]
    if "AGENT_VECTOR_ENABLED" in os.environ:
        config.vector_enabled = _parse_bool(os.environ["AGENT_VECTOR_ENABLED"])
    if "AGENT_TOP_K" in os.environ:
        config.top_k = int(os.environ["AGENT_TOP_K"])
    if "AGENT_REVIEW_BATCH_SIZE" in os.environ:
        config.review_batch_size = int(os.environ["AGENT_REVIEW_BATCH_SIZE"])
    if "AGENT_LOG_LEVEL" in os.environ:
        config.log_level = os.environ["AGENT_LOG_LEVEL"]

    return config
