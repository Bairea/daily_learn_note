from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


def utc_now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


@dataclass
class AtomicRecord:
    record_id: str
    source_md_path: str
    chunk_anchor: str
    raw_text: str
    category: str
    atomic_overview: str
    doc_keywords: list[str]
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "AtomicRecord":
        return AtomicRecord(**data)


@dataclass
class IngestReport:
    input_path: str
    records_count: int
    files_processed: int
    storage_dir: str
    diagnostics: dict[str, Any]


@dataclass
class Candidate:
    record: AtomicRecord
    score: float
    source: str


@dataclass
class AskResult:
    question: str
    query_keywords: list[str]
    answer: str
    evidence: list[dict[str, Any]]
    diagnostics: dict[str, Any]


@dataclass
class ReviewItem:
    record_id: str
    source_md_path: str
    prompt: str
    hint: str
    followup: str
    next_review_at: str
