from __future__ import annotations

from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import webbrowser

from study_agent.agent import StudyResearchAgent
from study_agent.config import build_config
from study_agent.logging_utils import setup_logging


def _page_template(body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Study Research Agent</title>
  <style>
    :root {{
      --bg: #f4efe6;
      --panel: #fffdf8;
      --ink: #1f1c18;
      --muted: #6a6258;
      --line: #d9cdbd;
      --accent: #1f5c4a;
      --accent-strong: #174536;
      --danger: #8f2d2d;
      --shadow: 0 18px 48px rgba(31, 28, 24, 0.10);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      background:
        radial-gradient(circle at top left, rgba(31, 92, 74, 0.08), transparent 28%),
        linear-gradient(180deg, #f7f1e7 0%, var(--bg) 100%);
      color: var(--ink);
    }}
    .shell {{
      width: min(1080px, calc(100vw - 32px));
      margin: 32px auto;
      display: grid;
      gap: 18px;
    }}
    .hero, .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      box-shadow: var(--shadow);
    }}
    .hero {{
      padding: 28px;
      position: relative;
      overflow: hidden;
    }}
    .hero::after {{
      content: "";
      position: absolute;
      inset: auto -60px -60px auto;
      width: 180px;
      height: 180px;
      background: radial-gradient(circle, rgba(31, 92, 74, 0.16), transparent 70%);
    }}
    .eyebrow {{
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: var(--accent);
      font-size: 12px;
      margin-bottom: 10px;
    }}
    h1 {{
      margin: 0 0 10px;
      font-size: clamp(32px, 5vw, 54px);
      line-height: 0.95;
      max-width: 10ch;
    }}
    .subtitle {{
      margin: 0;
      max-width: 62ch;
      color: var(--muted);
      font-size: 17px;
      line-height: 1.6;
    }}
    .panel {{
      padding: 22px;
    }}
    form {{
      display: grid;
      gap: 14px;
    }}
    label {{
      display: grid;
      gap: 8px;
      font-weight: 700;
      font-size: 15px;
    }}
    .hint {{
      font-weight: 400;
      color: var(--muted);
      font-size: 13px;
    }}
    input, textarea {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 14px 16px;
      font: inherit;
      background: #fff;
      color: var(--ink);
    }}
    textarea {{
      min-height: 132px;
      resize: vertical;
      line-height: 1.5;
    }}
    input:focus, textarea:focus {{
      outline: 2px solid rgba(31, 92, 74, 0.18);
      border-color: var(--accent);
    }}
    .actions {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      align-items: center;
    }}
    button {{
      border: 0;
      border-radius: 999px;
      padding: 13px 20px;
      background: var(--accent);
      color: #fff;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }}
    button:hover {{
      background: var(--accent-strong);
    }}
    .note {{
      color: var(--muted);
      font-size: 14px;
    }}
    .status {{
      padding: 14px 16px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: #faf7f1;
    }}
    .status.error {{
      border-color: rgba(143, 45, 45, 0.28);
      color: var(--danger);
      background: rgba(143, 45, 45, 0.06);
    }}
    .meta {{
      display: grid;
      gap: 8px;
      margin-bottom: 16px;
      color: var(--muted);
      font-size: 14px;
    }}
    .report {{
      white-space: pre-wrap;
      line-height: 1.6;
      padding: 18px;
      border-radius: 14px;
      border: 1px solid var(--line);
      background: #fff;
      overflow-x: auto;
    }}
    code {{
      font-family: "SFMono-Regular", Menlo, Monaco, monospace;
      font-size: 13px;
    }}
    @media (max-width: 640px) {{
      .shell {{ width: min(100vw - 18px, 1080px); margin: 18px auto; }}
      .hero, .panel {{ padding: 18px; }}
    }}
  </style>
</head>
<body>
  <main class="shell">
    {body}
  </main>
</body>
</html>
"""


def _home_html(
    default_source_dir: str,
    default_model: str,
    question: str = "",
    source_dir: str = "",
    status: str | None = None,
    is_error: bool = False,
    report: str | None = None,
    report_path: str | None = None,
    trace_path: str | None = None,
) -> str:
    status_block = ""
    if status:
        css_class = "status error" if is_error else "status"
        status_block = f'<div class="{css_class}">{escape(status)}</div>'

    result_block = ""
    if report:
        result_block = f"""
        <section class="panel">
          <div class="meta">
            <div><strong>Report file:</strong> <code>{escape(report_path or "")}</code></div>
            <div><strong>Trace file:</strong> <code>{escape(trace_path or "")}</code></div>
          </div>
          <div class="report">{escape(report)}</div>
        </section>
        """

    chosen_source_dir = source_dir or default_source_dir

    body = f"""
    <section class="hero">
      <div class="eyebrow">Localhost Interface</div>
      <h1>Study Research Agent</h1>
      <p class="subtitle">
        Ask a research question, point the agent at a folder of notes or documents, and get back a short academic brief with evidence tracking.
      </p>
    </section>
    <section class="panel">
      {status_block}
      <form method="post" action="/run">
        <label>
          Research Question
          <span class="hint">Use a coursework-style question that can be answered from your local files.</span>
          <textarea name="question" required placeholder="Example: Compare active recall and time blocking for exam preparation.">{escape(question)}</textarea>
        </label>
        <label>
          Source Folder
          <span class="hint">The app reads `.txt`, `.md`, and `.pdf` files from this folder.</span>
          <input type="text" name="source_dir" value="{escape(chosen_source_dir)}" required>
        </label>
        <label>
          Gemini Model
          <span class="hint">Defaults to the model configured in `.env`.</span>
          <input type="text" name="model" value="{escape(default_model)}">
        </label>
        <div class="actions">
          <button type="submit">Run Agent</button>
          <span class="note">Default sample folder: <code>{escape(default_source_dir)}</code></span>
        </div>
      </form>
    </section>
    {result_block}
    """
    return _page_template(body)


def serve_app(
    project_root: Path,
    host: str,
    port: int,
    open_browser: bool = False,
    source_dir: str | None = None,
    output_dir: str | None = None,
    model: str | None = None,
) -> None:
    base_config = build_config(
        project_root=project_root,
        source_dir=source_dir,
        output_dir=output_dir,
        model=model,
    )

    class AgentWebHandler(BaseHTTPRequestHandler):
        def _render(
            self,
            *,
            question: str = "",
            source_dir: str = "",
            model: str = "",
            status: str | None = None,
            is_error: bool = False,
            report: str | None = None,
            report_path: str | None = None,
            trace_path: str | None = None,
        ) -> None:
            html = _home_html(
                default_source_dir=str(base_config.source_dir),
                default_model=model or base_config.model,
                question=question,
                source_dir=source_dir,
                status=status,
                is_error=is_error,
                report=report,
                report_path=report_path,
                trace_path=trace_path,
            )
            payload = html.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            self._render(source_dir=str(base_config.source_dir), model=base_config.model)

        def do_POST(self) -> None:
            if self.path != "/run":
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length).decode("utf-8")
            form = parse_qs(raw_body)

            question = (form.get("question", [""])[0]).strip()
            source_dir = (form.get("source_dir", [""])[0]).strip()
            model = (form.get("model", [""])[0]).strip() or None

            if not question:
                self._render(
                    question=question,
                    source_dir=source_dir,
                    model=model or base_config.model,
                    status="Please enter a research question.",
                    is_error=True,
                )
                return

            config = build_config(
                project_root=project_root,
                source_dir=source_dir or None,
                output_dir=str(base_config.output_dir),
                model=model,
            )
            config.output_dir.mkdir(parents=True, exist_ok=True)
            logger = setup_logging(config.output_dir / "latest.log")
            agent = StudyResearchAgent(config=config, logger=logger)

            try:
                artifacts = agent.run(question=question)
                report = artifacts.report_path.read_text(encoding="utf-8")
                self._render(
                    question=question,
                    source_dir=source_dir or str(config.source_dir),
                    model=config.model,
                    status="Run completed successfully.",
                    report=report,
                    report_path=str(artifacts.report_path),
                    trace_path=str(artifacts.trace_path),
                )
            except Exception as exc:  # pragma: no cover - UI failure path
                self._render(
                    question=question,
                    source_dir=source_dir or str(config.source_dir),
                    model=config.model,
                    status=str(exc),
                    is_error=True,
                )

        def log_message(self, fmt: str, *args) -> None:
            return

    server = ThreadingHTTPServer((host, port), AgentWebHandler)
    url = f"http://{host}:{port}"
    print(f"Study Research Agent UI running at {url}")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Study Research Agent UI.")
    finally:
        server.server_close()
