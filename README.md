# Agentic Conversational RAG System

Full-stack conversational AI application built with a **Vanilla JavaScript / HTML / CSS** frontend and a **FastAPI + LangChain (LCEL)** backend. Incoming user queries are routed dynamically across **NL2SQL generation**, **Vector RAG retrieval (Dockerized ChromaDB)**, and **stateful general chat**, with conversation memory persisted in **SQLite (SQLAlchemy)** and follow-up pronouns resolved via a query-refinement chain.

## Architecture

- **Frontend (`frontend/`)**: Responsive single-page chat UI in pure ES6+ JavaScript (`index.html`, `styles.css`, `app.js`) with `localStorage` + API session sync, route badges, document upload, and live API health status.
- **API Layer (`src/main.py`)**: FastAPI server serving the static frontend at `/`, `/health`, `/sessions`, `/history/{session_id}`, `/chat`, `/upload`, and `/upload-text`.
- **Agentic Routing & Chains (`src/router.py`, `src/query_refiner.py`, `src/lcel_chain.py`, `src/n12sql.py`)**: LCEL chains powered by local `Ollama` (`llama3` and `nomic-embed-text`).
- **Persistence (`src/database.py`, `src/vector_store.py`)**: SQLAlchemy session history (`chat_memory.db`), sample business DB (`company_data.db`), and Dockerized ChromaDB.
- **Testing & CI (`tests/`, `.github/workflows/ci.yml`)**: `pytest` unit/API integration tests with isolated temporary SQLite databases and GitHub Actions CI.

## Quick Start

1. **Start ChromaDB & Ollama**
   ```bash
   docker compose up -d
   ollama pull llama3
   ollama pull nomic-embed-text
   ```

2. **Seed the sample SQLite database & install dependencies**
   ```bash
   pip install -r requirements.txt
   python seed_db.py
   ```

3. **Run the full-stack app**
   ```bash
   uvicorn src.main:app --reload --port 8080
   ```
   Open `http://localhost:8080` in your browser.

4. **Run automated tests**
   ```bash
   pytest -v
   ```
