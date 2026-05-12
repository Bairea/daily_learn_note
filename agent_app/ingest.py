from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass

from .errors import IngestError
from .models import AtomicRecord
from .text_utils import top_keywords


@dataclass
class ParsedChunk:
    category: str
    anchor: str
    text: str


def collect_markdown_files(input_path: str) -> list[str]:
    if not os.path.exists(input_path):
        raise IngestError(f"输入路径不存在: {input_path}")
    if os.path.isfile(input_path):
        return [input_path]
    result: list[str] = []
    for root, _, files in os.walk(input_path):
        for filename in files:
            if filename.endswith(".md"):
                result.append(os.path.join(root, filename))
    return sorted(result)


def parse_markdown_to_chunks(content: str) -> list[ParsedChunk]:
    chunks: list[ParsedChunk] = []
    lines = content.splitlines()
    current_category = "general"
    current_anchor = "intro"
    current_lines: list[str] = []

    def flush() -> None:
        if current_lines:
            text = "\n".join(current_lines).strip()
            if text:
                chunks.append(ParsedChunk(current_category, current_anchor, text))

    for line in lines:
        if line.startswith("## "):
            flush()
            current_lines = []
            current_category = line.replace("## ", "").strip()
            current_anchor = re.sub(r"\s+", "-", current_category.lower())
            continue
        if line.startswith("### "):
            flush()
            current_lines = []
            current_anchor = re.sub(r"\s+", "-", line.replace("### ", "").strip().lower())
            continue
        if line.strip().startswith("- "):
            current_lines.append(line.strip()[2:].strip())
        else:
            current_lines.append(line.strip())
    flush()
    return [c for c in chunks if len(c.text) >= 12]


def make_atomic_overview(text: str, category: str) -> str:
    sentences = re.split(r"[。！？\n]+", text)
    filtered = [s.strip() for s in sentences if s.strip()]
    brief = "；".join(filtered[:2])
    if not brief:
        brief = text[:120].strip()
    return f"{category}：{brief}"[:220]


def to_atomic_records(file_path: str, content: str) -> list[AtomicRecord]:
    chunks = parse_markdown_to_chunks(content)
    records: list[AtomicRecord] = []
    for idx, chunk in enumerate(chunks, start=1):
        raw_key = f"{file_path}:{chunk.anchor}:{idx}:{chunk.text[:48]}"
        record_id = hashlib.sha1(raw_key.encode("utf-8")).hexdigest()[:16]
        overview = make_atomic_overview(chunk.text, chunk.category)
        keywords = top_keywords(chunk.text + "\n" + chunk.category, limit=8)
        if not keywords:
            keywords = ["待整理"]
        records.append(
            AtomicRecord(
                record_id=record_id,
                source_md_path=file_path,
                chunk_anchor=chunk.anchor,
                raw_text=chunk.text,
                category=chunk.category,
                atomic_overview=overview,
                doc_keywords=keywords,
            )
        )
    return records
