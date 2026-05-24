from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import logging

from study_agent.config import AppConfig
from study_agent.documents import build_chunks, load_documents
from study_agent.gemini_client import GeminiClient
from study_agent.models import AgentPlan, CritiqueResult, DraftAnswer, RunArtifacts
from study_agent.prompts import critique_prompt, draft_prompt, plan_prompt, revision_prompt
from study_agent.retrieval import select_relevant_chunks
from study_agent.utils import extract_json_object, save_json, save_text, slugify, utc_timestamp


class StudyResearchAgent:
    def __init__(self, config: AppConfig, logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger
        self.llm = GeminiClient(api_key=config.api_key, model=config.model)

    def run(self, question: str) -> RunArtifacts:
        if not self.config.api_key:
            raise ValueError("Missing GEMINI_API_KEY. Add it to the environment or .env file.")
        if not self.config.source_dir.exists():
            raise FileNotFoundError(f"Source directory does not exist: {self.config.source_dir}")

        run_slug = f"{utc_timestamp()}-{slugify(question)[:40]}"
        run_dir = self.config.output_dir / run_slug
        run_dir.mkdir(parents=True, exist_ok=True)

        self.logger.info("Loading documents from %s", self.config.source_dir)
        documents = load_documents(self.config.source_dir)
        if not documents:
            raise ValueError(f"No supported source files found in {self.config.source_dir}")

        chunks = build_chunks(documents, chunk_size=self.config.chunk_size, overlap=self.config.chunk_overlap)
        self.logger.info("Loaded %s documents and built %s chunks", len(documents), len(chunks))

        source_names = [document.path.name for document in documents]
        self.logger.info("Planning answer")
        plan = self._build_plan(question=question, source_names=source_names, run_dir=run_dir)

        selected_chunks = select_relevant_chunks(
            chunks=chunks,
            question=question,
            plan=plan,
            limit=self.config.max_context_chunks,
        )
        self.logger.info("Selected %s chunks for answer generation", len(selected_chunks))

        draft = self._build_draft(question=question, plan=plan, chunks=selected_chunks, run_dir=run_dir)
        critique = self._critique(question=question, plan=plan, draft=draft, chunks=selected_chunks, run_dir=run_dir)

        if critique.revision_needed and self.config.critique_rounds > 0:
            self.logger.info("Revision requested by critique stage")
            draft = self._revise(
                question=question,
                plan=plan,
                draft=draft,
                critique=critique,
                chunks=selected_chunks,
                run_dir=run_dir,
            )

        report_text = self._compose_report(
            question=question,
            plan=plan,
            draft=draft,
            critique=critique,
            selected_chunks=selected_chunks,
        )
        report_path = run_dir / "report.md"
        trace_path = run_dir / "trace.json"
        save_text(report_path, report_text)
        save_json(
            trace_path,
            {
                "question": question,
                "model": self.config.model,
                "plan": asdict(plan),
                "draft": asdict(draft),
                "critique": asdict(critique),
                "selected_chunks": [chunk.chunk_id for chunk in selected_chunks],
                "source_files": source_names,
            },
        )

        self.logger.info("Saved report to %s", report_path)
        return RunArtifacts(run_dir=run_dir, report_path=report_path, trace_path=trace_path)

    def _build_plan(self, question: str, source_names: list[str], run_dir: Path) -> AgentPlan:
        prompt = plan_prompt(question, source_names)
        payload = self._generate_structured(stage_name="plan", prompt=prompt, run_dir=run_dir)
        return AgentPlan(
            objective=payload.get("objective", question),
            sub_questions=payload.get("sub_questions", []),
            search_terms=payload.get("search_terms", []),
            answer_sections=payload.get("answer_sections", []),
        )

    def _build_draft(self, question: str, plan: AgentPlan, chunks, run_dir: Path) -> DraftAnswer:
        prompt = draft_prompt(question, plan, chunks)
        payload = self._generate_structured(stage_name="draft", prompt=prompt, run_dir=run_dir)
        return DraftAnswer(
            answer_markdown=payload.get("answer_markdown", "").strip(),
            citations=payload.get("citations", []),
            assumptions=payload.get("assumptions", []),
            confidence=payload.get("confidence", "medium"),
        )

    def _critique(self, question: str, plan: AgentPlan, draft: DraftAnswer, chunks, run_dir: Path) -> CritiqueResult:
        prompt = critique_prompt(question, plan, draft, chunks)
        payload = self._generate_structured(stage_name="critique", prompt=prompt, run_dir=run_dir)
        return CritiqueResult(
            revision_needed=bool(payload.get("revision_needed", False)),
            issues=payload.get("issues", []),
            missing_evidence=payload.get("missing_evidence", []),
            suggested_improvements=payload.get("suggested_improvements", []),
        )

    def _revise(
        self,
        question: str,
        plan: AgentPlan,
        draft: DraftAnswer,
        critique: CritiqueResult,
        chunks,
        run_dir: Path,
    ) -> DraftAnswer:
        prompt = revision_prompt(question, plan, draft, critique, chunks)
        payload = self._generate_structured(stage_name="revision", prompt=prompt, run_dir=run_dir)
        return DraftAnswer(
            answer_markdown=payload.get("answer_markdown", "").strip(),
            citations=payload.get("citations", []),
            assumptions=payload.get("assumptions", []),
            confidence=payload.get("confidence", "medium"),
        )

    def _generate_structured(self, stage_name: str, prompt: str, run_dir: Path) -> dict:
        prompt_path = run_dir / f"{stage_name}_prompt.txt"
        response_path = run_dir / f"{stage_name}_response.txt"
        save_text(prompt_path, prompt)

        raw_response = self.llm.generate(prompt)
        save_text(response_path, raw_response)

        try:
            return extract_json_object(raw_response)
        except ValueError as exc:
            self.logger.error("Failed to parse JSON for stage %s", stage_name)
            raise ValueError(
                f"Stage '{stage_name}' returned invalid JSON. Check {response_path.name} in the run folder."
            ) from exc

    def _compose_report(
        self,
        question: str,
        plan: AgentPlan,
        draft: DraftAnswer,
        critique: CritiqueResult,
        selected_chunks,
    ) -> str:
        lines = [
            "# Academic Research Brief",
            "",
            "## Research Question",
            question,
            "",
            "## Final Response",
            draft.answer_markdown,
            "",
            "## Research Plan",
            f"- Objective: {plan.objective}",
            f"- Sub-questions: {', '.join(plan.sub_questions) or 'None'}",
            f"- Key terms: {', '.join(plan.search_terms) or 'None'}",
            f"- Planned sections: {', '.join(plan.answer_sections) or 'None'}",
            "",
            "## Quality Check",
            f"- Revision required after review: {'Yes' if critique.revision_needed else 'No'}",
            f"- Review issues: {', '.join(critique.issues) or 'None'}",
            f"- Missing evidence areas: {', '.join(critique.missing_evidence) or 'None'}",
            f"- Final confidence level: {draft.confidence}",
            "",
            "## Evidence Base",
        ]

        for chunk in selected_chunks:
            lines.extend(
                [
                    f"- {chunk.chunk_id} | {chunk.source_path.name}",
                    f"  Excerpt: {chunk.text[:220].replace(chr(10), ' ')}...",
                ]
            )

        if draft.assumptions:
            lines.extend(
                [
                    "",
                    "## Stated Assumptions",
                ]
            )
            for assumption in draft.assumptions:
                lines.append(f"- {assumption}")

        return "\n".join(lines).strip() + "\n"
