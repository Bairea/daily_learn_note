from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    db_path: Path
    log_level: str
    embedding_dim: int

    @staticmethod
    def from_env() -> "AppConfig":
        db_raw = os.getenv("KG_AGENT_DB_PATH", "agent_app/data/kg_agent.db")
        db_path = Path(db_raw)
        if not db_path.is_absolute():
            db_path = Path.cwd() / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return AppConfig(
            db_path=db_path,
            log_level=os.getenv("KG_AGENT_LOG_LEVEL", "INFO"),
            embedding_dim=int(os.getenv("KG_AGENT_EMBEDDING_DIM", "64")),
        )
