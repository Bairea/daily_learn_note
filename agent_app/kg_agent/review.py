from __future__ import annotations

from kg_agent.storage import AgentStorage


def build_review_payload(storage: AgentStorage, limit: int) -> dict:
    rows = storage.list_recent_for_review(limit)
    items = []
    for row in rows:
        items.append(
            {
                "atomic_id": row["atomic_id"],
                "source": f"{row['source_md_path']}#{row['chunk_anchor']}",
                "overview": row["atomic_overview"],
                "next_action": "生成回忆问题并在24小时内复习一次",
            }
        )
    return {"review_items": items, "count": len(items)}
