from pathlib import Path

from study_agent.documents import build_chunks, load_documents


def test_load_documents_and_chunking(tmp_path: Path) -> None:
    file_path = tmp_path / "notes.md"
    file_path.write_text("Paragraph one.\n\nParagraph two with extra detail.", encoding="utf-8")

    documents = load_documents(tmp_path)
    assert len(documents) == 1
    assert documents[0].title == "notes"

    chunks = build_chunks(documents, chunk_size=20, overlap=5)
    assert len(chunks) >= 2
    assert chunks[0].source_path == file_path
