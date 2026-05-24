from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AppConfig:
    project_root: Path
    source_dir: Path
    output_dir: Path
    api_key: str
    model: str = "gemini-2.5-flash"
    chunk_size: int = 1400
    chunk_overlap: int = 150
    max_context_chunks: int = 8
    critique_rounds: int = 1


def load_dotenv(project_root: Path) -> None:
    env_path = project_root / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def build_config(
    project_root: Path,
    source_dir: str | None,
    output_dir: str | None,
    model: str | None,
) -> AppConfig:
    load_dotenv(project_root)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    chosen_model = (model or os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip()

    return AppConfig(
        project_root=project_root,
        source_dir=(project_root / (source_dir or "sample_data")).resolve(),
        output_dir=(project_root / (output_dir or "reports")).resolve(),
        api_key=api_key,
        model=chosen_model,
    )
