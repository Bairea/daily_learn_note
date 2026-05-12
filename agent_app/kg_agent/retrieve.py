from __future__ import annotations

import json

from kg_agent.embedding import cosine_similarity, embed_text
from kg_agent.llm import generate_query_keywords
from kg_agent.models import Candidate
from kg_agent.storage import AgentStorage
from kg_agent.text_utils import tokenize


def _k_retrieve(records, query_keywords: list[str]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for row in records:
        doc_keywords = set(json.loads(row["doc_keywords"]))
        overlap = doc_keywords.intersection(query_keywords)
        if overlap:
            scores[row["atomic_id"]] = len(overlap) / max(len(query_keywords), 1)
    return scores


def _v_retrieve(vectors, question_embedding: list[float]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for row in vectors:
        emb = json.loads(row["embedding"])
        scores[row["atomic_id"]] = cosine_similarity(question_embedding, emb)
    return scores


def ask_question(storage: AgentStorage, question: str, top_k: int, logger) -> dict:
    query_keywords = generate_query_keywords(question)
    if not query_keywords:
        query_keywords = tokenize(question)[:6]
    records = storage.list_records()
    vectors = storage.list_vectors()

    k_scores = _k_retrieve(records, query_keywords)
    v_scores = _v_retrieve(vectors, embed_text(question))

    fallback_used = False
    if not v_scores:
        fallback_used = True

    candidates: list[Candidate] = []
    rows_by_id = {row["atomic_id"]: row for row in records}
    for atomic_id, row in rows_by_id.items():
        k_score = k_scores.get(atomic_id, 0.0)
        v_score = v_scores.get(atomic_id, 0.0)
        fused = 0.45 * k_score + 0.55 * v_score
        if fused <= 0:
            continue
        candidates.append(
            Candidate(
                atomic_id=atomic_id,
                source_md_path=row["source_md_path"],
                chunk_anchor=row["chunk_anchor"],
                atomic_overview=row["atomic_overview"],
                raw_text=row["raw_text"],
                k_score=k_score,
                v_score=v_score,
                fused_score=fused,
            )
        )
    candidates.sort(key=lambda item: item.fused_score, reverse=True)
    selected = candidates[:top_k]

    storage.log_query(question, query_keywords, fallback_used)
    logger.info("ask_done", extra={"top_k": len(selected)})

    evidence = []
    for item in selected:
        hit = "K/V"
        if item.k_score > 0 and item.v_score <= 0:
            hit = "K"
        elif item.v_score > 0 and item.k_score <= 0:
            hit = "V"
        evidence.append(
            {
                "atomic_id": item.atomic_id,
                "source": f"{item.source_md_path}#{item.chunk_anchor}",
                "hit": hit,
                "atomic_overview": item.atomic_overview,
                "k_score": round(item.k_score, 4),
                "v_score": round(item.v_score, 4),
                "fused_score": round(item.fused_score, 4),
            }
        )

    if evidence:
        answer = "；".join(x["atomic_overview"] for x in evidence[:2])
    else:
        answer = "当前未检索到高置信证据，建议补充更具体的问题或先执行 ingest。"

    return {
        "question": question,
        "query_keywords": query_keywords,
        "fallback_used": fallback_used,
        "answer": answer,
        "evidence": evidence,
    }
