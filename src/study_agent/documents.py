from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from study_agent.models import DocumentChunk, SourceDocument


SUPPORTED_SUFFIXES = {".md", ".pdf", ".txt"}


def discover_source_files(source_dir: Path) -> list[Path]:
    files = [path for path in source_dir.rglob("*") if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES]
    return sorted(files)


def read_document(path: Path) -> SourceDocument:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        content = "\n".join(pages).strip()
    else:
        content = path.read_text(encoding="utf-8").strip()

    return SourceDocument(path=path, title=path.stem.replace("_", " "), content=content)


def load_documents(source_dir: Path) -> list[SourceDocument]:
    return [read_document(path) for path in discover_source_files(source_dir)]


def chunk_document(document: SourceDocument, chunk_size: int, overlap: int) -> list[DocumentChunk]:
    text = document.content.strip()
    if not text:
        return []

    chunks: list[DocumentChunk] = []
    start = 0
    counter = 1
    text_length = len(text)

    while start < text_length:
        end = min(text_length, start + chunk_size)
        if end < text_length:
            paragraph_break = text.rfind("\n\n", start, end)
            sentence_break = text.rfind(". ", start, end)
            split_at = max(paragraph_break, sentence_break)
            if split_at > start + (chunk_size // 2):
                end = split_at + 1

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document.path.stem}-chunk-{counter}",
                    source_path=document.path,
                    source_title=document.title,
                    text=chunk_text,
                    start_char=start,
                    end_char=end,
                )
            )
            counter += 1

        if end >= text_length:
            break
        start = max(0, end - overlap)

    return chunks


def build_chunks(documents: list[SourceDocument], chunk_size: int, overlap: int) -> list[DocumentChunk]:
    all_chunks: list[DocumentChunk] = []
    for document in documents:
        all_chunks.extend(chunk_document(document, chunk_size=chunk_size, overlap=overlap))
    return all_chunks
