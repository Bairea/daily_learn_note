from __future__ import annotations

from .models import AskResult, Candidate


def compose_answer(question: str, query_keywords: list[str], candidates: list[Candidate], diagnostics: dict[str, object], top_k: int) -> AskResult:
    top_candidates = candidates[:top_k]
    if not top_candidates:
        answer = "未命中有效证据，请补充更具体的问题或先执行 ingest。"
        evidence: list[dict[str, object]] = []
    else:
        points = [f"{idx}. {c.record.atomic_overview}" for idx, c in enumerate(top_candidates, start=1)]
        degrade_hint = ""
        if diagnostics.get("vector_degraded"):
            degrade_hint = "（当前已降级为关键词主路径，语义召回可能不完整）"
        answer = f"基于检索证据，建议回答如下{degrade_hint}：\n" + "\n".join(points)
        evidence = [
            {
                "record_id": c.record.record_id,
                "source": c.source,
                "score": round(c.score, 4),
                "trace_path": f"{c.record.source_md_path}#{c.record.chunk_anchor}",
                "doc_keywords": c.record.doc_keywords,
            }
            for c in top_candidates
        ]
    return AskResult(
        question=question,
        query_keywords=query_keywords,
        answer=answer,
        evidence=evidence,
        diagnostics=diagnostics,
    )
