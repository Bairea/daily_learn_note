from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from kg_agent.models import AtomicRecord


class AgentStorage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS atomic_records (
                    atomic_id TEXT PRIMARY KEY,
                    source_md_path TEXT NOT NULL,
                    chunk_anchor TEXT NOT NULL,
                    topic_keywords TEXT NOT NULL,
                    llm_category TEXT NOT NULL,
                    sub_note_index INTEGER NOT NULL,
                    atomic_overview TEXT NOT NULL,
                    doc_keywords TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    raw_text TEXT NOT NULL,
                    date TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS vector_index (
                    atomic_id TEXT PRIMARY KEY,
                    embedding TEXT NOT NULL,
                    source_md_path TEXT NOT NULL,
                    chunk_anchor TEXT NOT NULL,
                    FOREIGN KEY(atomic_id) REFERENCES atomic_records(atomic_id)
                );
                CREATE TABLE IF NOT EXISTS query_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    query_keywords TEXT NOT NULL,
                    fallback_used INTEGER NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.commit()

    def upsert_atomic_record(self, record: AtomicRecord, embedding: list[float]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO atomic_records (
                    atomic_id, source_md_path, chunk_anchor, topic_keywords, llm_category,
                    sub_note_index, atomic_overview, doc_keywords, confidence, raw_text, date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(atomic_id) DO UPDATE SET
                    source_md_path=excluded.source_md_path,
                    chunk_anchor=excluded.chunk_anchor,
                    topic_keywords=excluded.topic_keywords,
                    llm_category=excluded.llm_category,
                    sub_note_index=excluded.sub_note_index,
                    atomic_overview=excluded.atomic_overview,
                    doc_keywords=excluded.doc_keywords,
                    confidence=excluded.confidence,
                    raw_text=excluded.raw_text,
                    date=excluded.date
                """,
                (
                    record.atomic_id,
                    record.source_md_path,
                    record.chunk_anchor,
                    json.dumps(record.topic_keywords, ensure_ascii=False),
                    record.llm_category,
                    record.sub_note_index,
                    record.atomic_overview,
                    json.dumps(record.doc_keywords, ensure_ascii=False),
                    record.confidence,
                    record.raw_text,
                    record.date,
                ),
            )
            conn.execute(
                """
                INSERT INTO vector_index (atomic_id, embedding, source_md_path, chunk_anchor)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(atomic_id) DO UPDATE SET
                    embedding=excluded.embedding,
                    source_md_path=excluded.source_md_path,
                    chunk_anchor=excluded.chunk_anchor
                """,
                (
                    record.atomic_id,
                    json.dumps(embedding),
                    record.source_md_path,
                    record.chunk_anchor,
                ),
            )
            conn.commit()

    def list_records(self) -> list[sqlite3.Row]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM atomic_records ORDER BY created_at DESC"
            ).fetchall()
        return rows

    def list_vectors(self) -> list[sqlite3.Row]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM vector_index").fetchall()
        return rows

    def log_query(self, question: str, query_keywords: list[str], fallback_used: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO query_logs (question, query_keywords, fallback_used)
                VALUES (?, ?, ?)
                """,
                (question, json.dumps(query_keywords, ensure_ascii=False), int(fallback_used)),
            )
            conn.commit()

    def list_recent_for_review(self, limit: int) -> list[sqlite3.Row]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT atomic_id, atomic_overview, source_md_path, chunk_anchor, date
                FROM atomic_records
                ORDER BY date DESC, created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return rows
