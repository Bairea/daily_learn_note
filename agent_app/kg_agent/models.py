from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AtomicRecord:
    atomic_id: str
    source_md_path: str
    chunk_anchor: str
    topic_keywords: list[str]
    llm_category: str
    sub_note_index: int
    atomic_overview: str
    doc_keywords: list[str]
    confidence: float
    raw_text: str
    date: str


@dataclass
class Candidate:
    atomic_id: str
    source_md_path: str
    chunk_anchor: str
    atomic_overview: str
    raw_text: str
    k_score: float
    v_score: float
    fused_score: float


@dataclass
class IndexReport:
    source_md_path: str
    total: int
    success: int
    failed: int
    failures: list[dict[str, str]]
