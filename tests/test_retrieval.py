from pathlib import Path

from study_agent.models import AgentPlan, DocumentChunk
from study_agent.retrieval import select_relevant_chunks


def test_select_relevant_chunks_prefers_keyword_overlap() -> None:
    chunk_a = DocumentChunk(
        chunk_id="a",
        source_path=Path("a.md"),
        source_title="a",
        text="Time blocking improves focus and reduces context switching.",
        start_char=0,
        end_char=60,
    )
    chunk_b = DocumentChunk(
        chunk_id="b",
        source_path=Path("b.md"),
        source_title="b",
        text="Sleep helps memory consolidation for students.",
        start_char=0,
        end_char=50,
    )

    plan = AgentPlan(
        objective="Explain study productivity techniques",
        sub_questions=["How does time blocking improve focus?"],
        search_terms=["time", "blocking", "focus"],
        answer_sections=["Benefits"],
    )

    result = select_relevant_chunks([chunk_b, chunk_a], "What is time blocking?", plan, limit=1)
    assert result[0].chunk_id == "a"
