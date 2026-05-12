from __future__ import annotations

from datetime import datetime, timedelta

from .models import AtomicRecord, ReviewItem


def _next_review_at(review_count: int) -> datetime:
    day_offsets = [1, 2, 4, 7, 14, 30]
    offset = day_offsets[min(review_count, len(day_offsets) - 1)]
    return datetime.utcnow() + timedelta(days=offset)


def build_review_items(records: list[AtomicRecord], review_state: dict[str, dict[str, object]], batch_size: int) -> list[ReviewItem]:
    now = datetime.utcnow()
    due_records: list[AtomicRecord] = []
    for record in records:
        state = review_state.get(record.record_id, {})
        next_review_raw = state.get("next_review_at")
        if not next_review_raw:
            due_records.append(record)
            continue
        next_review = datetime.fromisoformat(str(next_review_raw).replace("Z", ""))
        if next_review <= now:
            due_records.append(record)

    selected = due_records[:batch_size]
    items: list[ReviewItem] = []
    for record in selected:
        state = review_state.get(record.record_id, {})
        review_count = int(state.get("review_count", 0))
        next_time = _next_review_at(review_count)
        items.append(
            ReviewItem(
                record_id=record.record_id,
                source_md_path=record.source_md_path,
                prompt=f"请回忆：{record.atomic_overview}",
                hint=f"关键词：{', '.join(record.doc_keywords[:4])}",
                followup="请给出一个可实践的例子，并说明边界条件。",
                next_review_at=next_time.isoformat(timespec='seconds') + "Z",
            )
        )
    return items
