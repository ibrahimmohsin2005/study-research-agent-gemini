from __future__ import annotations

import re
from collections import Counter

from study_agent.models import AgentPlan, DocumentChunk


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def score_chunk(chunk: DocumentChunk, query_terms: list[str]) -> int:
    if not query_terms:
        return 0
    chunk_terms = Counter(tokenize(chunk.text))
    score = 0
    for term in query_terms:
        score += chunk_terms.get(term, 0)
    return score


def select_relevant_chunks(
    chunks: list[DocumentChunk],
    question: str,
    plan: AgentPlan,
    limit: int,
) -> list[DocumentChunk]:
    query_terms = tokenize(question)
    for item in plan.sub_questions + plan.search_terms + plan.answer_sections:
        query_terms.extend(tokenize(item))

    ranked = sorted(
        chunks,
        key=lambda chunk: (score_chunk(chunk, query_terms), -chunk.start_char),
        reverse=True,
    )
    return [chunk for chunk in ranked[:limit] if score_chunk(chunk, query_terms) > 0] or ranked[:limit]
