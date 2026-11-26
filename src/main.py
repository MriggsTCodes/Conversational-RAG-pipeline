import os
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from langchain_core.documents import Document
from langchain_ollama import ChatOllama
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel

from src.database import (
    clear_chat_history,
    get_chat_history,
    list_sessions,
    save_message,
)
from src.ingestion import ingest_and_chunk_documents
from src.lcel_chain import build_rag_chain
from src.n12sql import build_sql_chain
from src.query_refiner import build_refiner_chain
from src.router import route_question
from src.vector_store import get_retriever, store_documents

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DATA_DIR = BASE_DIR / "data"

app = FastAPI(title="Agentic Conversational RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@lru_cache(maxsize=1)
def get_llm():
    """Lazily initialize the local Ollama chat model."""
    return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3"))


class ChatRequest(BaseModel):
    session_id: str
    question: str


class TextUploadRequest(BaseModel):
    filename: str
    content: str


def _format_history(history) -> str:
    return "\n".join(f"User: {m.user_query}\nAI: {m.ai_response}" for m in history)


def _refine_query(llm, session_id: str, question: str) -> str:
    history = get_chat_history(session_id)
    history_text = _format_history(history)
    if not history_text:
        return question
    refiner_chain = build_refiner_chain(llm)
    return refiner_chain.invoke({"chat_history": history_text, "question": question})


@app.get("/")
def serve_frontend():
    """Serve the Vanilla JavaScript chat interface."""
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "Agentic Conversational RAG API is running"}


@app.get("/health")
def health_check():
    """Liveness endpoint for the frontend and monitoring."""
    return {"status": "ok"}


@app.get("/sessions")
def get_sessions_endpoint():
    """Return persisted conversation session IDs."""
    return {"sessions": list_sessions()}


@app.get("/history/{session_id}")
def get_history_endpoint(session_id: str, limit: int = 50):
    """Return stored chat history for a session in chronological order."""
    messages = get_chat_history(session_id, limit=limit)
    return {
        "session_id": session_id,
        "messages": [
            {
                "id": m.id,
                "user_query": m.user_query,
                "ai_response": m.ai_response,
                "timestamp": m.timestamp.isoformat() if m.timestamp else None,
            }
            for m in messages
        ],
    }


@app.delete("/history/{session_id}")
def delete_history_endpoint(session_id: str):
    """Clear stored chat history for a session."""
    deleted = clear_chat_history(session_id)
    return {"session_id": session_id, "deleted": deleted}


@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    session_id = request.session_id.strip()
    question = request.question.strip()
    if not session_id or not question:
        raise HTTPException(
            status_code=400,
            detail="session_id and question must not be empty.",
        )

    decision = route_question(question)
    llm = get_llm()

    if decision == "sql_route":
        search_query = _refine_query(llm, session_id, question)
        sql_chain = build_sql_chain(llm)
        sql_code = sql_chain.invoke({"question": search_query})
        reply = f"Here is the SQL query I generated:\n{sql_code}"
        save_message(session_id, question, reply)
        return {"reply": reply, "route": decision, "refined_query": search_query}

    if decision == "vector_route":
        search_query = _refine_query(llm, session_id, question)
        retriever = get_retriever()
        chain = build_rag_chain(retriever, llm)
        result = chain.invoke(search_query)
        save_message(session_id, question, result)
        return {"reply": result, "route": decision, "refined_query": search_query}

    history = get_chat_history(session_id)
    history_text = _format_history(history)
    full_prompt = (
        f"Chat History:\n{history_text}\n\nNew Question: {question}"
        if history_text
        else question
    )
    response = llm.invoke(full_prompt)
    reply = response.content if hasattr(response, "content") else str(response)
    save_message(session_id, question, reply)
    return {"reply": reply, "route": decision, "refined_query": question}


@app.post("/upload")
def upload_endpoint():
    """Chunk and index all .txt documents in the data/ folder."""
    chunks = ingest_and_chunk_documents(str(DATA_DIR))
    if not chunks:
        return {"status": "No .txt documents found in data/ directory.", "chunks": 0}
    store_documents(chunks)
    return {
        "status": f"Successfully uploaded and indexed {len(chunks)} chunks!",
        "chunks": len(chunks),
    }


@app.post("/upload-text")
def upload_text_endpoint(payload: TextUploadRequest):
    """Upload a single text document from the browser UI and index its chunks."""
    raw_name = Path(payload.filename.strip()).name
    content = payload.content.strip()
    if not raw_name or not content:
        raise HTTPException(
            status_code=400,
            detail="filename and content must not be empty.",
        )

    safe_name = raw_name if raw_name.endswith(".txt") else f"{Path(raw_name).stem}.txt"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dest = DATA_DIR / safe_name
    dest.write_text(content, encoding="utf-8")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(
        [Document(page_content=content, metadata={"source": safe_name})]
    )
    store_documents(chunks)
    return {
        "status": f"Indexed '{safe_name}' ({len(chunks)} chunks).",
        "filename": safe_name,
        "chunks": len(chunks),
    }
