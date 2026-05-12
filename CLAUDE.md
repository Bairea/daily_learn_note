# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

每日学习笔记 (Daily Learning Note) - A knowledge graph agent that processes Markdown notes, supports hybrid K+V retrieval, and provides spaced repetition review.

## Commands

### Run the agent CLI
```bash
python -m agent_app.cli <command>
```

### Ingest notes
```bash
python -m agent_app.cli ingest --input examples/notes --storage-dir .agent_data
```

### Query the knowledge base
```bash
python -m agent_app.cli ask --question "向量故障时如何保证检索可用" --storage-dir .agent_data
```

### Simulate vector failure (for testing graceful degradation)
```bash
python -m agent_app.cli ask --question "向量故障时如何保证检索可用" --simulate-vector-failure --storage-dir .agent_data
```

### Generate review items
```bash
python -m agent_app.cli review --storage-dir .agent_data
```

### Run tests
```bash
python -m pytest tests/ -v
```

## Architecture

### Core Components

- **`app.py:AgentApp`** - Main orchestrator class; coordinates ingest, ask, and review flows
- **`cli.py`** - CLI entry point; parses arguments and delegates to `AgentApp`
- **`storage.py:Storage`** - JSON file-based persistence; manages `records.json`, `kv_index.json`, `vector_index.json`, `review_state.json`
- **`retriever.py`** - Hybrid retrieval with K-route (keyword) + V-route (term vector); fusion via score summation
- **`ingest.py`** - Parses Markdown files into atomic records using `##` sections as categories and `###` subsections as anchors
- **`review.py`** - Spaced repetition scheduler using intervals [1, 2, 4, 7, 14, 30] days

### Data Flow

1. **Ingest**: Markdown file → `parse_markdown_to_chunks` → `to_atomic_records` → JSON storage + rebuild indexes
2. **Ask**: Question → `generate_query_keywords` → K-route (keyword match) + V-route (cosine similarity) → score fusion → `compose_answer`
3. **Review**: Load records + review state → select due items → schedule next review → update state

### Retrieval Strategy

- **K-route**: Matches `query_keywords` against `doc_keywords` and tokenized text; score = keyword hit count
- **V-route**: Cosine similarity between query term vector and `atomic_overview` term vector; disabled when `vector_enabled=False` or on failure
- **Fusion**: K+V candidates merged, scores summed; falls back to K-only when vector degrades

### Storage Structure (`.agent_data/`)

| File | Content |
|------|---------|
| `records.json` | List of `AtomicRecord` objects |
| `kv_index.json` | Keyword → record_id mapping |
| `vector_index.json` | record_id → term vector mapping |
| `review_state.json` | record_id → {review_count, last_reviewed_at, next_review_at} |

### Configuration

`config.py:load_config()` merges `agent-config.json` (optional) with environment variables:
- `AGENT_STORAGE_DIR` - storage directory path
- `AGENT_VECTOR_ENABLED` - enable/disable vector retrieval
- `AGENT_TOP_K` - number of candidates to return
- `AGENT_LOG_LEVEL` - logging level

## Key Constraints

- Vector index uses only `atomic_overview` for term vector generation
- K-route uses `doc_keywords` + tokenized `raw_text` + tokenized `atomic_overview`
- Answer evidence must include `source_md_path#chunk_anchor` trace path
- Answer evidence must include `trace_path` field with original file path and anchor
