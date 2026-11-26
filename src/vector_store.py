import os
from functools import lru_cache

import chromadb
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings


@lru_cache(maxsize=1)
def get_embedder():
    """Lazily initialize the Ollama embedding model."""
    model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    return OllamaEmbeddings(model=model)


@lru_cache(maxsize=1)
def get_http_client():
    """Lazily initialize the Chroma HTTP client so imports work offline/in tests."""
    host = os.getenv("CHROMA_HOST", "localhost")
    port = int(os.getenv("CHROMA_PORT", "8000"))
    return chromadb.HttpClient(host=host, port=port)


def get_vector_store():
    """Returns the Chroma vector store instance (reusable)."""
    return Chroma(
        client=get_http_client(),
        embedding_function=get_embedder(),
        collection_name=os.getenv("CHROMA_COLLECTION", "my_knowledge_base"),
    )


def store_documents(chunked_documents):
    """Stores chunked documents into the vector database."""
    if not chunked_documents:
        return
    vector_store = get_vector_store()
    vector_store.add_documents(chunked_documents)


def get_retriever():
    """Returns a retriever that the LCEL chain can use to search."""
    vector_store = get_vector_store()
    return vector_store.as_retriever()
