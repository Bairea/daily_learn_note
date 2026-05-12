from __future__ import annotations

import hashlib
import re


STOPWORDS = {
    "的",
    "了",
    "和",
    "是",
    "在",
    "与",
    "及",
    "并",
    "进行",
    "一个",
    "我们",
    "可以",
    "这个",
    "以及",
}


def split_atomic_chunks(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    chunks: list[str] = []
    buffer: list[str] = []
    for line in lines:
        if line.startswith("#") and buffer:
            chunks.append("\n".join(buffer))
            buffer = [line]
            continue
        buffer.append(line)
        if len(" ".join(buffer)) > 280:
            chunks.append("\n".join(buffer))
            buffer = []
    if buffer:
        chunks.append("\n".join(buffer))
    return chunks


def tokenize(text: str) -> list[str]:
    lowered = text.lower()
    alpha_words = re.findall(r"[a-z0-9_]+", lowered)
    zh_chunks = re.findall(r"[\u4e00-\u9fff]+", lowered)
    zh_tokens: list[str] = []
    for chunk in zh_chunks:
        if len(chunk) == 1:
            zh_tokens.append(chunk)
            continue
        for idx in range(len(chunk) - 1):
            zh_tokens.append(chunk[idx : idx + 2])
    words = alpha_words + zh_tokens
    return [w for w in words if w not in STOPWORDS]


def stable_id(prefix: str, payload: str) -> str:
    digest = hashlib.md5(payload.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}_{digest}"
