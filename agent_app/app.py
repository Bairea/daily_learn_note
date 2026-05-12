from __future__ import annotations

import logging
import os
import time
from collections import Counter

from .composer import compose_answer
from .config import AppConfig
from .ingest import collect_markdown_files, to_atomic_records
from .models import AskResult, IngestReport, ReviewItem
from .retriever import generate_query_keywords, retrieve_hybrid
from .review import build_review_items
from .storage import Storage

logger = logging.getLogger(__name__)


class AgentApp:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.storage = Storage(config.storage_dir)

    def ingest(self, input_path: str) -> IngestReport:
        start = time.perf_counter()
        markdown_files = collect_markdown_files(input_path)
        records = self.storage.load_records()
        existing_ids = {r.record_id for r in records}

        files_processed = 0
        category_counter: Counter[str] = Counter()
        for file_path in markdown_files:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            new_records = to_atomic_records(file_path, content)
            for record in new_records:
                if record.record_id in existing_ids:
                    continue
                records.append(record)
                existing_ids.add(record.record_id)
                category_counter[record.category] += 1
            files_processed += 1

        self.storage.save_records(records)
        self.storage.rebuild_indexes(records)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info("ingest finished files=%s records=%s", files_processed, len(records))
        return IngestReport(
            input_path=input_path,
            records_count=len(records),
            files_processed=files_processed,
            storage_dir=os.path.abspath(self.config.storage_dir),
            diagnostics={
                "duration_ms": duration_ms,
                "categories": dict(category_counter),
            },
        )

    def ask(self, question: str, vector_fail_mode: bool = False) -> AskResult:
        records = self.storage.load_records()
        kv_index = self.storage.load_kv_index()
        vectors = self.storage.load_vector_index()
        query_keywords = generate_query_keywords(question)
        candidates, diagnostics = retrieve_hybrid(
            question=question,
            query_keywords=query_keywords,
            kv_index=kv_index,
            vectors=vectors,
            records=records,
            vector_enabled=self.config.vector_enabled,
            vector_fail_mode=vector_fail_mode,
        )
        diagnostics["records_total"] = len(records)
        return compose_answer(question, query_keywords, candidates, diagnostics, self.config.top_k)

    def review(self) -> list[ReviewItem]:
        records = self.storage.load_records()
        state = self.storage.load_review_state()
        items = build_review_items(records, state, self.config.review_batch_size)

        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        for item in items:
            entry = state.get(item.record_id, {})
            current_count = int(entry.get("review_count", 0))
            state[item.record_id] = {
                "review_count": current_count + 1,
                "last_reviewed_at": now_iso,
                "next_review_at": item.next_review_at,
            }
        self.storage.save_review_state(state)
        return items
