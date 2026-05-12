from __future__ import annotations

from collections import Counter

from kg_agent.text_utils import tokenize


def generate_atomic_overview(raw_text: str) -> str:
    compact = " ".join(raw_text.split())
    if len(compact) <= 180:
        return compact
    return compact[:180]


def generate_doc_keywords(raw_text: str, limit: int = 8) -> list[str]:
    tokens = tokenize(raw_text)
    counts = Counter(tokens)
    return [token for token, _ in counts.most_common(limit)]


def generate_query_keywords(question: str, limit: int = 6) -> list[str]:
    tokens = tokenize(question)
    counts = Counter(tokens)
    return [token for token, _ in counts.most_common(limit)]


def classify_text(raw_text: str) -> str:
    lowered = raw_text.lower()
    if "qa" in lowered or "问题" in raw_text or "回答" in raw_text:
        return "qa"
    if "复习" in raw_text or "回顾" in raw_text:
        return "review"
    if "提示词" in raw_text or "agent" in lowered:
        return "agent_engineering"
    return "general_learning"
