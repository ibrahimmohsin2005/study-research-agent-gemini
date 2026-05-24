# Project Summary

## What Was Built

This project is a small agentic application called **Study Research Agent**. It is built in raw Python and uses the Gemini API through Google's official `google-genai` SDK. The purpose of the application is to answer a research-style academic question by reading local files and producing a short coursework-style response.

The user gives the system a question and points it at a folder of local documents. The application supports `.txt`, `.md`, and `.pdf` files. It reads those files, breaks them into chunks, retrieves the most relevant evidence, and then asks Gemini to generate a structured answer. After that, the system runs a critique step and, if needed, performs one revision pass before saving the final report.

The application can be used in two ways:

- a command-line interface for direct execution
- a lightweight browser interface served locally on `localhost`

The browser UI was intentionally kept simple so the project remains easy to explain in a university presentation or viva.

## Agentic Workflow

The application is not a single prompt wrapper. It uses a visible multi-step workflow:

1. Load local documents from a source folder.
2. Chunk the documents into manageable evidence units.
3. Ask Gemini to create a research plan.
4. Retrieve the most relevant chunks for the question and plan.
5. Ask Gemini to draft an academic response using only the retrieved evidence.
6. Ask Gemini to critique the draft for unsupported claims, weak structure, or missing limitations.
7. Ask Gemini to revise the answer if the critique recommends changes.
8. Save the final report, trace metadata, prompts, and raw model responses.

Because the system plans, retrieves evidence, critiques itself, and revises its output, it qualifies as a practical agentic application for a student project.

## Design Patterns Used

### 1. Pipeline Pattern

The application is structured as a pipeline where output from one stage becomes input to the next stage. The major stages are planning, retrieval, drafting, critique, and revision. This makes the behavior easy to understand, test, and demonstrate.

### 2. Separation of Concerns

Different responsibilities are separated into dedicated modules:

- `documents.py` handles file loading and chunking
- `retrieval.py` handles evidence ranking
- `prompts.py` defines prompt templates
- `gemini_client.py` isolates Gemini API access
- `agent.py` coordinates the end-to-end workflow
- `web_ui.py` provides the local browser interface

This improves maintainability and makes the code easier to discuss from a software engineering perspective.

### 3. Adapter Pattern

`gemini_client.py` acts like an adapter between the application and the external Gemini SDK. The rest of the code does not directly depend on SDK details. This makes it easier to swap or modify the model integration later.

### 4. Template-Based Prompting

Prompt generation is centralized in `prompts.py`. Each stage uses a fixed prompt template with clear rules and a required JSON schema. This creates predictable outputs and reduces fragile prompt behavior.

### 5. Fail-Fast Validation

The system validates important conditions early. For example, it checks for a missing API key, a missing source folder, and invalid JSON returned by the model. This prevents silent failure and makes debugging easier.

### 6. Traceability / Audit Trail

Each run stores:

- the final report
- a JSON trace
- the exact prompts sent to Gemini
- the raw responses returned by Gemini

This is useful for debugging, reproducibility, and demonstrating system transparency in an academic setting.

## Why The Architecture Fits The Project

The design is intentionally modest. A university project does not need a large production stack to be credible. What matters more is that the system has:

- a clear problem to solve
- a structured agent loop
- evidence-based output
- safe handling of configuration
- testable non-LLM logic
- a simple interface for demonstration

This project balances simplicity with enough engineering discipline to be called production-ready for a student submission.
