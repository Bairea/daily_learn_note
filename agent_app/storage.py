from __future__ import annotations

import json
import os
from collections import defaultdict
from typing import Any

from .models import AtomicRecord
from .text_utils import term_vector, tokenize


class Storage:
    def __init__(self, storage_dir: str) -> None:
        self.storage_dir = storage_dir
        self.records_path = os.path.join(storage_dir, "records.json")
        self.kv_index_path = os.path.join(storage_dir, "kv_index.json")
        self.vector_index_path = os.path.join(storage_dir, "vector_index.json")
        self.review_state_path = os.path.join(storage_dir, "review_state.json")
        os.makedirs(storage_dir, exist_ok=True)

    def load_records(self) -> list[AtomicRecord]:
        if not os.path.exists(self.records_path):
            return []
        with open(self.records_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        return [AtomicRecord.from_dict(item) for item in payload]

    def save_records(self, records: list[AtomicRecord]) -> None:
        with open(self.records_path, "w", encoding="utf-8") as f:
            json.dump([r.to_dict() for r in records], f, ensure_ascii=False, indent=2)

    def rebuild_indexes(self, records: list[AtomicRecord]) -> None:
        kv: dict[str, list[str]] = defaultdict(list)
        vectors: dict[str, dict[str, int]] = {}
        for record in records:
            expanded_keywords = set(record.doc_keywords)
            expanded_keywords.update(tokenize(record.raw_text))
            expanded_keywords.update(tokenize(record.atomic_overview))
            for kw in expanded_keywords:
                if record.record_id not in kv[kw]:
                    kv[kw].append(record.record_id)
            vectors[record.record_id] = dict(term_vector(record.atomic_overview))
        with open(self.kv_index_path, "w", encoding="utf-8") as f:
            json.dump(kv, f, ensure_ascii=False, indent=2)
        with open(self.vector_index_path, "w", encoding="utf-8") as f:
            json.dump(vectors, f, ensure_ascii=False, indent=2)

    def load_kv_index(self) -> dict[str, list[str]]:
        if not os.path.exists(self.kv_index_path):
            return {}
        with open(self.kv_index_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_vector_index(self) -> dict[str, dict[str, int]]:
        if not os.path.exists(self.vector_index_path):
            return {}
        with open(self.vector_index_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_review_state(self) -> dict[str, Any]:
        if not os.path.exists(self.review_state_path):
            return {}
        with open(self.review_state_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_review_state(self, state: dict[str, Any]) -> None:
        with open(self.review_state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
