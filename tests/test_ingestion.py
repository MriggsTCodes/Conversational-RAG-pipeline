from src.ingestion import ingest_and_chunk_documents


def test_ingest_missing_directory_returns_empty(tmp_path):
    assert ingest_and_chunk_documents(str(tmp_path / "does_not_exist")) == []


def test_ingest_empty_directory_returns_empty(tmp_path):
    assert ingest_and_chunk_documents(str(tmp_path)) == []


def test_ingest_and_chunk_txt_documents(tmp_path):
    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("Agentic RAG pipeline documentation. " * 100, encoding="utf-8")

    chunks = ingest_and_chunk_documents(str(tmp_path))
    assert len(chunks) >= 2
    assert all(chunk.page_content.strip() for chunk in chunks)
