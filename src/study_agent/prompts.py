from __future__ import annotations

import json

from study_agent.models import AgentPlan, CritiqueResult, DocumentChunk, DraftAnswer


def _chunks_block(chunks: list[DocumentChunk]) -> str:
    lines: list[str] = []
    for chunk in chunks:
        lines.append(
            "\n".join(
                [
                    f"[{chunk.chunk_id}]",
                    f"Source: {chunk.source_path.name}",
                    chunk.text,
                ]
            )
        )
    return "\n\n".join(lines)


def plan_prompt(question: str, source_names: list[str]) -> str:
    return f"""
You are the planning module of a university coursework research agent.
Your job is to break the question into a small, defensible research plan using only the local source files.
Think like a student preparing a short academic response, not like a chatbot.
Return valid JSON only using this schema:
{{
  "objective": "string",
  "sub_questions": ["string"],
  "search_terms": ["string"],
  "answer_sections": ["string"]
}}

User question:
{question}

Available source files:
{json.dumps(source_names, indent=2)}

Planning rules:
- Keep the objective narrow and directly tied to the user question.
- Produce 2 to 4 sub-questions max.
- Prefer answer sections such as Introduction, Main Findings, Limitations, and Conclusion when they fit.
- Do not mention tools, JSON, or internal agent steps in the plan itself.
""".strip()


def draft_prompt(question: str, plan: AgentPlan, chunks: list[DocumentChunk]) -> str:
    plan_json = json.dumps(
        {
            "objective": plan.objective,
            "sub_questions": plan.sub_questions,
            "search_terms": plan.search_terms,
            "answer_sections": plan.answer_sections,
        },
        indent=2,
    )
    return f"""
You are the writing module of a university coursework research agent.
Write like a strong student submission: clear, grounded, concise, and slightly formal.
Use only the provided evidence. Do not invent facts or claim evidence you do not have.
Return valid JSON only using this schema:
{{
  "answer_markdown": "string",
  "citations": ["chunk_id"],
  "assumptions": ["string"],
  "confidence": "low|medium|high"
}}

Question:
{question}

Plan:
{plan_json}

Evidence chunks:
{_chunks_block(chunks)}

Requirements:
- Write in a clean academic tone that still feels natural.
- Structure the answer with short markdown headings when useful.
- Prefer this shape when appropriate: Introduction, Main Findings, Limitations, Conclusion.
- Keep claims modest and evidence-based.
- Use inline citations in the answer like [source: chunk_id].
- Include a short limitations note if the local evidence is narrow or incomplete.
- If evidence is limited, say that clearly.
- Do not use hype, filler, or generic AI phrases.
""".strip()


def critique_prompt(question: str, plan: AgentPlan, draft: DraftAnswer, chunks: list[DocumentChunk]) -> str:
    plan_json = json.dumps(
        {
            "objective": plan.objective,
            "sub_questions": plan.sub_questions,
            "search_terms": plan.search_terms,
            "answer_sections": plan.answer_sections,
        },
        indent=2,
    )
    draft_json = json.dumps(
        {
            "answer_markdown": draft.answer_markdown,
            "citations": draft.citations,
            "assumptions": draft.assumptions,
            "confidence": draft.confidence,
        },
        indent=2,
    )
    return f"""
You are the review module of a university coursework research agent.
Audit the draft as if you are checking it before submission.
Check the draft against the evidence and plan.
Return valid JSON only using this schema:
{{
  "revision_needed": true,
  "issues": ["string"],
  "missing_evidence": ["string"],
  "suggested_improvements": ["string"]
}}

Question:
{question}

Plan:
{plan_json}

Draft:
{draft_json}

Evidence chunks:
{_chunks_block(chunks)}

Review rules:
- Flag unsupported claims, vague wording, weak structure, and missing limitations.
- Prefer concise criticism that can directly guide one revision pass.
- If the draft already fits the evidence and question well, set revision_needed to false.
""".strip()


def revision_prompt(
    question: str,
    plan: AgentPlan,
    draft: DraftAnswer,
    critique: CritiqueResult,
    chunks: list[DocumentChunk],
) -> str:
    critique_json = json.dumps(
        {
            "revision_needed": critique.revision_needed,
            "issues": critique.issues,
            "missing_evidence": critique.missing_evidence,
            "suggested_improvements": critique.suggested_improvements,
        },
        indent=2,
    )
    return f"""
You are the revision module of a university coursework research agent.
Revise the answer using the critique and evidence, with the goal of producing a submission-ready response.
Return valid JSON only using this schema:
{{
  "answer_markdown": "string",
  "citations": ["chunk_id"],
  "assumptions": ["string"],
  "confidence": "low|medium|high"
}}

Question:
{question}

Plan objective:
{plan.objective}

Current draft:
{draft.answer_markdown}

Critique:
{critique_json}

Evidence chunks:
{_chunks_block(chunks)}

Requirements:
- Keep the answer concise, structured, and academically credible.
- Remove unsupported claims.
- Strengthen clarity and flow where the critique identified problems.
- Keep a short limitations note if evidence is incomplete.
- Preserve inline citations in the form [source: chunk_id].
- Do not mention the existence of the agent, prompt, or critique process.
""".strip()
