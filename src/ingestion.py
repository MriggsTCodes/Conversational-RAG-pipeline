from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter



def ingest_and_chunk_documents(directory_path: str) -> List[Document]:
    """
    Walks a directory, loads .txt documents, and chunks them.
    """
    
    # 1. Initialize the DirectoryLoader targeting the directory_path 
    loader = DirectoryLoader(
        directory_path,
        glob="**/*.txt",
        loader_cls=TextLoader,
    )
    

    # 2. Call .load() on your loader to get the raw documents
    raw_docs = loader.load()
    
    # 3. Initialize the RecursiveCharacterTextSplitter with the correct size and overlap
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size = 1000,
        chunk_overlap = 200,
    )
    
    # 4. Call .split_documents() to chunk the raw documents
    final_chunks = text_splitter.split_documents(raw_docs)
    
    return final_chunks # Make sure this variable name matches what you defined in step 4
