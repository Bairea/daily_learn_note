from __future__ import annotations

from datetime import date
from pathlib import Path

from kg_agent.embedding import embed_text
from kg_agent.llm import classify_text, generate_atomic_overview, generate_doc_keywords
from kg_agent.models import AtomicRecord, IndexReport
from kg_agent.storage import AgentStorage
from kg_agent.text_utils import split_atomic_chunks, stable_id


def ingest_markdown_file(storage: AgentStorage, input_path: Path, note_date: str | None, logger) -> dict:
    raw = input_path.read_text(encoding="utf-8")
    chunks = split_atomic_chunks(raw)
    used_date = note_date or date.today().isoformat()
    failures: list[dict[str, str]] = []
    success = 0

    for index, chunk in enumerate(chunks, start=1):
        try:
            atomic_id = stable_id("atomic", f"{input_path}:{index}:{chunk}")
            overview = generate_atomic_overview(chunk)
            doc_keywords = generate_doc_keywords(chunk)
            record = AtomicRecord(
                atomic_id=atomic_id,
                source_md_path=str(input_path),
                chunk_anchor=f"chunk-{index}",
                topic_keywords=doc_keywords[:5],
                llm_category=classify_text(chunk),
                sub_note_index=index,
                atomic_overview=overview,
                doc_keywords=doc_keywords,
                confidence=0.8,
                raw_text=chunk,
                date=used_date,
            )
            embedding = embed_text(overview)
            storage.upsert_atomic_record(record, embedding)
            success += 1
        except Exception as exc:
            logger.exception("ingest_failed")
            failures.append({"chunk": str(index), "reason": str(exc)})

    report = IndexReport(
        source_md_path=str(input_path),
        total=len(chunks),
        success=success,
        failed=len(failures),
        failures=failures,
    )
    return {
        "source_md_path": report.source_md_path,
        "total": report.total,
        "success": report.success,
        "failed": report.failed,
        "failures": report.failures,
    }
