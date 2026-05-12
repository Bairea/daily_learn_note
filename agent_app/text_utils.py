from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = {
    "的",
    "了",
    "和",
    "是",
    "在",
    "对",
    "与",
    "及",
    "将",
    "如何",
    "什么",
    "一个",
    "我们",
    "可以",
    "这个",
    "that",
    "this",
    "for",
    "with",
    "and",
    "the",
    "to",
}


def tokenize(text: str) -> list[str]:
    lowered = text.lower()
    raw_words = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]{2,}", lowered)
    words: list[str] = []
    for token in raw_words:
        words.append(token)
        if re.fullmatch(r"[\u4e00-\u9fff]{3,}", token):
            for idx in range(len(token) - 1):
                words.append(token[idx : idx + 2])
    return [w for w in words if w not in STOPWORDS]


def top_keywords(text: str, limit: int = 8) -> list[str]:
    tokens = tokenize(text)
    if not tokens:
        return []
    counts = Counter(tokens)
    first_pos: dict[str, int] = {}
    for idx, token in enumerate(tokens):
        first_pos.setdefault(token, idx)
    ordered = sorted(counts.items(), key=lambda x: (-x[1], first_pos[x[0]]))
    return [token for token, _ in ordered[:limit]]


def term_vector(text: str) -> Counter[str]:
    return Counter(tokenize(text))


def cosine_similarity(v1: Counter[str], v2: Counter[str]) -> float:
    if not v1 or not v2:
        return 0.0
    dot = sum(v1[k] * v2[k] for k in v1.keys() & v2.keys())
    norm1 = math.sqrt(sum(v * v for v in v1.values()))
    norm2 = math.sqrt(sum(v * v for v in v2.values()))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return dot / (norm1 * norm2)
