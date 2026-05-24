# Study Research Agent

Study Research Agent is a small agentic application built in raw Python for a university project. It answers a research-style question from local files by running a visible multi-step workflow and producing a coursework-style academic brief:

1. It reads local source files.
2. It asks Gemini to create a plan.
3. It retrieves the most relevant evidence chunks.
4. It asks Gemini to draft an answer with citations.
5. It asks Gemini to critique that answer.
6. It revises once if the critique finds problems.

The goal is not a fancy interface. The goal is a clean, inspectable agent loop that looks credible in a demo, report, or viva.

## Features

- Raw Python CLI, no web framework required
- Local browser UI powered by Python's standard library HTTP server
- Gemini API integration through the official `google-genai` SDK
- Local document ingestion for `.txt`, `.md`, and `.pdf`
- Evidence retrieval before answer generation
- Critique and revision pass
- Academic-style answer prompts with explicit limitations
- Saved report and JSON trace for each run
- Basic tests for non-LLM logic

## Project Structure

```text
.
├── main.py
├── requirements.txt
├── sample_data/
├── src/study_agent/
├── tests/
└── reports/
```

## Setup

1. Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file:

```bash
cp .env.example .env
```

4. Put your Gemini API key in `.env`:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

### How To Get A Gemini API Key

1. Open Google AI Studio.
2. Go to the API keys page.
3. Create a new Gemini API key or use the default key Google AI Studio provides for new users.
4. Paste that key into your local `.env` file.

The key should stay local only. Do not commit `.env` to GitHub.

## Usage

Run against the included sample files:

```bash
python3 main.py run --question "Explain whether time blocking is useful for university students."
```

Start the local browser UI:

```bash
python3 main.py serve --open-browser
```

Or open it yourself at `http://127.0.0.1:8000`.

## Quick Start

```bash
cd "agentic application GEN-AI"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# add your Gemini API key to .env
python3 main.py serve --open-browser
```

Run against your own folder of notes:

```bash
python3 main.py run \
  --question "Compare active recall and time blocking for exam preparation." \
  --source-dir ./sample_data
```

List supported files in a source folder:

```bash
python3 main.py inspect --source-dir ./sample_data
```

## Output

Each run creates a timestamped folder in `reports/` with:

- `report.md`: final answer and supporting notes
- `trace.json`: plan, critique, selected chunks, and source list
- `plan_prompt.txt`, `draft_prompt.txt`, `critique_prompt.txt`, `revision_prompt.txt`: saved prompts
- matching `*_response.txt` files: raw Gemini outputs for each stage
- `latest.log`: latest application log file in the root `reports/` folder

## Why This Counts As Agentic

This project is not a single prompt wrapper. It has:

- a planning stage
- a retrieval step
- memory in the form of persisted run state
- a critique stage
- a revision action based on critique

That is enough to justify calling it an agentic application for a university project.

## Testing

```bash
PYTHONPATH=src python3 -m pytest tests
```

## Notes

- Gemini setup is based on the official Google GenAI Python SDK and current Gemini text-generation docs.
- This app is intentionally simple so you can explain every part in a viva or class demo.
