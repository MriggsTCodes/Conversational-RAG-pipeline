from pathlib import Path
from typing import List

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def ingest_and_chunk_documents(directory_path: str) -> List[Document]:
    """Walks a directory, loads .txt documents, and splits them into chunks."""
    target = Path(directory_path)
    if not target.exists() or not target.is_dir():
        return []

    loader = DirectoryLoader(
        str(target),
        glob="**/*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    raw_docs = loader.load()
    if not raw_docs:
        return []

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )
    return text_splitter.split_documents(raw_docs)
