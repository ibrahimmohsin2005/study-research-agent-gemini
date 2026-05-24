from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class SourceDocument:
    path: Path
    title: str
    content: str


@dataclass(slots=True)
class DocumentChunk:
    chunk_id: str
    source_path: Path
    source_title: str
    text: str
    start_char: int
    end_char: int


@dataclass(slots=True)
class AgentPlan:
    objective: str
    sub_questions: list[str] = field(default_factory=list)
    search_terms: list[str] = field(default_factory=list)
    answer_sections: list[str] = field(default_factory=list)


@dataclass(slots=True)
class DraftAnswer:
    answer_markdown: str
    citations: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    confidence: str = "medium"


@dataclass(slots=True)
class CritiqueResult:
    revision_needed: bool
    issues: list[str] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)
    suggested_improvements: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RunArtifacts:
    run_dir: Path
    report_path: Path
    trace_path: Path
