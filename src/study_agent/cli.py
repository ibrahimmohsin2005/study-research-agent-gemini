from __future__ import annotations

import argparse
from pathlib import Path

from study_agent.agent import StudyResearchAgent
from study_agent.config import build_config
from study_agent.logging_utils import setup_logging
from study_agent.web_ui import serve_app


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Agentic CLI research assistant built with raw Python and Gemini API."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run the study research agent.")
    run_parser.add_argument("--question", required=True, help="Research question to answer.")
    run_parser.add_argument("--source-dir", help="Folder containing .txt, .md, or .pdf sources.")
    run_parser.add_argument("--output-dir", help="Folder where reports and traces are saved.")
    run_parser.add_argument("--model", help="Gemini model name. Defaults to .env or gemini-2.5-flash.")

    inspect_parser = subparsers.add_parser("inspect", help="List supported files in the source directory.")
    inspect_parser.add_argument("--source-dir", help="Folder containing .txt, .md, or .pdf sources.")
    inspect_parser.add_argument("--model", help="Ignored. Present for consistent CLI shape.", default=None)
    inspect_parser.add_argument("--output-dir", help="Ignored. Present for consistent CLI shape.", default=None)

    serve_parser = subparsers.add_parser("serve", help="Start a small localhost browser UI.")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Host to bind the local web server.")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port to bind the local web server.")
    serve_parser.add_argument("--source-dir", help="Default folder containing .txt, .md, or .pdf sources.")
    serve_parser.add_argument("--output-dir", help="Folder where reports and traces are saved.")
    serve_parser.add_argument("--model", help="Gemini model name. Defaults to .env or gemini-2.5-flash.")
    serve_parser.add_argument("--open-browser", action="store_true", help="Open the UI in the default browser.")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    config = build_config(
        project_root=project_root,
        source_dir=getattr(args, "source_dir", None),
        output_dir=getattr(args, "output_dir", None),
        model=getattr(args, "model", None),
    )

    config.output_dir.mkdir(parents=True, exist_ok=True)
    logger = setup_logging(config.output_dir / "latest.log")

    if args.command == "inspect":
        for path in sorted(config.source_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in {".md", ".pdf", ".txt"}:
                print(path)
        return 0

    if args.command == "serve":
        serve_app(
            project_root=project_root,
            host=args.host,
            port=args.port,
            open_browser=args.open_browser,
            source_dir=str(config.source_dir),
            output_dir=str(config.output_dir),
            model=config.model,
        )
        return 0

    agent = StudyResearchAgent(config=config, logger=logger)
    artifacts = agent.run(question=args.question)
    print(f"Report: {artifacts.report_path}")
    print(f"Trace: {artifacts.trace_path}")
    return 0
