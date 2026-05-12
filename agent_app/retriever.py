from __future__ import annotations

import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .errors import RetrievalError
from .models import AtomicRecord, Candidate
from .text_utils import cosine_similarity, term_vector, top_keywords


def generate_query_keywords(question: str, limit: int = 6) -> list[str]:
    keywords = top_keywords(question, limit=limit)
    if not keywords and question.strip():
        keywords = [question.strip()[:16]]
    return keywords


def retrieve_k_route(
    query_keywords: list[str],
    kv_index: dict[str, list[str]],
    record_map: dict[str, AtomicRecord],
) -> list[Candidate]:
    score_map: Counter[str] = Counter()
    for keyword in query_keywords:
        for record_id in kv_index.get(keyword, []):
            score_map[record_id] += 1
    candidates: list[Candidate] = []
    for record_id, score in score_map.items():
        record = record_map.get(record_id)
        if record:
            candidates.append(Candidate(record=record, score=float(score), source="K"))
    return sorted(candidates, key=lambda c: c.score, reverse=True)


def retrieve_v_route(
    question: str,
    vectors: dict[str, dict[str, int]],
    record_map: dict[str, AtomicRecord],
    fail_mode: bool = False,
) -> list[Candidate]:
    if fail_mode:
        raise RetrievalError("模拟向量检索故障")
    query_vec = term_vector(question)
    candidates: list[Candidate] = []
    for record_id, vector in vectors.items():
        record = record_map.get(record_id)
        if not record:
            continue
        score = cosine_similarity(query_vec, Counter(vector))
        if score > 0:
            candidates.append(Candidate(record=record, score=score, source="V"))
    return sorted(candidates, key=lambda c: c.score, reverse=True)


def retrieve_hybrid(
    question: str,
    query_keywords: list[str],
    kv_index: dict[str, list[str]],
    vectors: dict[str, dict[str, int]],
    records: list[AtomicRecord],
    vector_enabled: bool,
    vector_fail_mode: bool,
) -> tuple[list[Candidate], dict[str, object]]:
    record_map = {r.record_id: r for r in records}
    diagnostics: dict[str, object] = {
        "vector_degraded": False,
        "vector_error": "",
        "timing_ms": {},
        "hits": {"K": 0, "V": 0},
    }
    start_all = time.perf_counter()

    start_k = time.perf_counter()
    k_candidates = retrieve_k_route(query_keywords, kv_index, record_map)
    diagnostics["timing_ms"]["k_route"] = round((time.perf_counter() - start_k) * 1000, 2)
    diagnostics["hits"]["K"] = len(k_candidates)

    v_candidates: list[Candidate] = []
    if vector_enabled:
        start_v = time.perf_counter()
        try:
            v_candidates = retrieve_v_route(question, vectors, record_map, fail_mode=vector_fail_mode)
        except RetrievalError as exc:
            diagnostics["vector_degraded"] = True
            diagnostics["vector_error"] = str(exc)
        diagnostics["timing_ms"]["v_route"] = round((time.perf_counter() - start_v) * 1000, 2)
    else:
        diagnostics["vector_degraded"] = True
        diagnostics["vector_error"] = "配置关闭向量检索"
        diagnostics["timing_ms"]["v_route"] = 0.0
    diagnostics["hits"]["V"] = len(v_candidates)

    with ThreadPoolExecutor(max_workers=2) as executor:
        k_future = executor.submit(lambda: k_candidates)
        v_future = executor.submit(lambda: v_candidates)
        k_output = k_future.result()
        v_output = v_future.result()

    fused_map: dict[str, Candidate] = {}
    for candidate in k_output:
        fused_map[candidate.record.record_id] = Candidate(candidate.record, candidate.score, candidate.source)
    for candidate in v_output:
        existing = fused_map.get(candidate.record.record_id)
        if existing:
            existing.score += candidate.score
            existing.source = "K+V"
        else:
            fused_map[candidate.record.record_id] = candidate

    fused = sorted(fused_map.values(), key=lambda c: c.score, reverse=True)
    diagnostics["timing_ms"]["total"] = round((time.perf_counter() - start_all) * 1000, 2)
    return fused, diagnostics
