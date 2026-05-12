# Knowledge Graph Agent Runbook

## 1. 准备

- Python 3.10+
- 默认本地 SQLite，无需额外服务

## 2. 入库

```bash
python3 agent_app/main.py ingest --input examples/sample_daily_note.md
```

## 3. 提问

```bash
python3 agent_app/main.py ask --question "今天关于向量检索和关键词融合的核心结论是什么？"
```

## 4. 复习建议

```bash
python3 agent_app/main.py review --limit 5
```

## 5. 关键约束

- V 仅使用 `atomic_overview` 生成向量
- K 使用 `doc_keywords` 与 `query_keywords`
- 回答必须返回 `source_md_path#chunk_anchor`
