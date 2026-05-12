# Agent 应用最小运行手册

## 1. 环境要求

- Python 3.10+
- 无第三方依赖，使用标准库即可运行

## 2. 最小示例

```bash
python -m agent_app.cli ingest --input examples/notes --storage-dir .agent_data
python -m agent_app.cli ask --question "向量故障时如何保证检索可用" --storage-dir .agent_data
python -m agent_app.cli ask --question "向量故障时如何保证检索可用" --simulate-vector-failure --storage-dir .agent_data
python -m agent_app.cli review --storage-dir .agent_data
```

## 3. 命令说明

- `ingest`：读取 Markdown 笔记并执行原子化抽取，写入 records/KV/vector 索引
- `ask`：生成 `query_keywords`，执行 K 路与 V 路召回，融合重排后输出证据路径
- `review`：根据复习状态输出回忆问题、提示和追问，并更新下次复习时间

## 4. 诊断字段

- `diagnostics.vector_degraded`：是否发生向量降级
- `diagnostics.vector_error`：降级原因
- `diagnostics.timing_ms`：K 路、V 路、总耗时
- `evidence[].trace_path`：证据原文路径与 anchor
