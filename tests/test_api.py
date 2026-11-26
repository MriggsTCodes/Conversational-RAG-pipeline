from types import SimpleNamespace

from fastapi.testclient import TestClient

import src.main as main_module
from src.database import save_message

client = TestClient(main_module.app)


class FakeRunnable:
    def __init__(self, output):
        self.output = output

    def invoke(self, _payload):
        return self.output


class FakeLLM:
    def __init__(self, reply_text):
        self.reply_text = reply_text

    def invoke(self, _prompt):
        return SimpleNamespace(content=self.reply_text)


def test_frontend_and_static_assets_served():
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "text/html" in root_res.headers["content-type"]
    assert "Agentic RAG" in root_res.text

    js_res = client.get("/static/app.js")
    assert js_res.status_code == 200
    assert "sendQuestion" in js_res.text


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_chat_rejects_empty_fields():
    res_empty_session = client.post("/chat", json={"session_id": "   ", "question": "Hello"})
    assert res_empty_session.status_code == 400

    res_empty_question = client.post("/chat", json={"session_id": "s1", "question": "   "})
    assert res_empty_question.status_code == 400


def test_chat_general_route_persists_and_clears_history(monkeypatch):
    monkeypatch.setattr(main_module, "get_llm", lambda: FakeLLM("General AI reply"))

    chat_res = client.post(
        "/chat",
        json={"session_id": "sess-1", "question": "Explain how routing works"},
    )
    assert chat_res.status_code == 200
    body = chat_res.json()
    assert body["route"] == "general_chat_route"
    assert body["reply"] == "General AI reply"

    hist_res = client.get("/history/sess-1")
    assert hist_res.status_code == 200
    messages = hist_res.json()["messages"]
    assert len(messages) == 1
    assert messages[0]["user_query"] == "Explain how routing works"
    assert messages[0]["ai_response"] == "General AI reply"

    sessions_res = client.get("/sessions")
    assert "sess-1" in sessions_res.json()["sessions"]

    del_res = client.delete("/history/sess-1")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] == 1
    assert client.get("/history/sess-1").json()["messages"] == []


def test_chat_sql_route_with_history_refinement(monkeypatch):
    save_message("sql-sess", "List users", "SELECT * FROM employees")
    monkeypatch.setattr(main_module, "get_llm", lambda: FakeLLM("unused"))
    monkeypatch.setattr(
        main_module,
        "build_refiner_chain",
        lambda _llm: FakeRunnable("List Engineering employees from the database"),
    )
    monkeypatch.setattr(
        main_module,
        "build_sql_chain",
        lambda _llm: FakeRunnable("SELECT name FROM employees WHERE department = 'Engineering'"),
    )

    res = client.post(
        "/chat",
        json={"session_id": "sql-sess", "question": "Filter their database by Engineering"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["route"] == "sql_route"
    assert body["refined_query"] == "List Engineering employees from the database"
    assert "SELECT name FROM employees" in body["reply"]


def test_chat_vector_route(monkeypatch):
    monkeypatch.setattr(main_module, "get_llm", lambda: FakeLLM("unused"))
    monkeypatch.setattr(main_module, "get_retriever", lambda: object())
    monkeypatch.setattr(
        main_module,
        "build_rag_chain",
        lambda _retriever, _llm: FakeRunnable("Answer grounded in vector chunks"),
    )

    res = client.post(
        "/chat",
        json={"session_id": "vec-sess", "question": "What is in the uploaded document?"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["route"] == "vector_route"
    assert body["reply"] == "Answer grounded in vector chunks"


def test_upload_text_endpoint(monkeypatch, tmp_path):
    data_dir = tmp_path / "data"
    stored = []
    monkeypatch.setattr(main_module, "DATA_DIR", data_dir)
    monkeypatch.setattr(main_module, "store_documents", lambda chunks: stored.extend(chunks))

    res = client.post(
        "/upload-text",
        json={"filename": "notes.md", "content": "FastAPI backend with Vanilla JS UI."},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "notes.txt"
    assert body["chunks"] == 1
    assert len(stored) == 1
    assert (data_dir / "notes.txt").exists()


def test_upload_folder_endpoint(monkeypatch, tmp_path):
    data_dir = tmp_path / "data"
    stored = []
    monkeypatch.setattr(main_module, "DATA_DIR", data_dir)
    monkeypatch.setattr(main_module, "store_documents", lambda chunks: stored.extend(chunks))

    empty_res = client.post("/upload")
    assert empty_res.status_code == 200
    assert empty_res.json()["chunks"] == 0

    data_dir.mkdir(parents=True)
    (data_dir / "policy.txt").write_text("Leave policy details.", encoding="utf-8")

    pop_res = client.post("/upload")
    assert pop_res.status_code == 200
    assert pop_res.json()["chunks"] == 1
    assert len(stored) == 1
