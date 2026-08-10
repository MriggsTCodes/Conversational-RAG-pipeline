from langchain_chroma import Chroma
import chromadb
from langchain_ollama import OllamaEmbeddings
# Initialize these ONCE at the module level (shared by both functions)
embedder = OllamaEmbeddings(model="nomic-embed-text")
http_client = chromadb.HttpClient(host="localhost", port=8000)

def get_vector_store():
    """Returns the Chroma vector store instance (reusable)."""
    vector_store = Chroma(
        client=http_client,
        embedding_function=embedder,
        collection_name="my_knowledge_base",
    )
    return vector_store

def store_documents(chunked_documents):
    """Stores chunked documents into the vector database."""
    vector_store = get_vector_store()

    vector_store.add_documents(chunked_documents)
    # YOUR CODE HERE: Use the vector_store to add the chunked_documents
    # (Hint: You already wrote this method in Module 2!)

def get_retriever():
    
    """Returns a retriever that the LCEL chain can use to search."""
    vector_store = get_vector_store()

    return vector_store.as_retriever()
    # YOUR CODE HERE: Call .as_retriever() on the vector_store and return it
    # (Hint: .as_retriever() converts a vector store into a LangChain-compatible search tool)
