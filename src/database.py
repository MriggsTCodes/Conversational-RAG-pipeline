import datetime
import os
from sqlalchemy import Column, DateTime, Integer, String, create_engine, func
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


class ChatMessage(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    user_query = Column(String, nullable=False)
    ai_response = Column(String, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


def _create_engine(db_url: str | None = None):
    url = db_url or os.getenv("CHAT_DB_URL", "sqlite:///chat_memory.db")
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


engine = _create_engine()
Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def configure_database(db_url: str):
    """Rebind the module engine/sessionmaker (useful for isolated tests)."""
    global engine, SessionLocal
    engine = _create_engine(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def save_message(session_id: str, user_query: str, ai_response: str) -> None:
    """Persist a single user/assistant exchange to the database."""
    db = SessionLocal()
    try:
        msg = ChatMessage(
            session_id=session_id,
            user_query=user_query,
            ai_response=ai_response,
        )
        db.add(msg)
        db.commit()
    finally:
        db.close()


def get_chat_history(session_id: str, limit: int = 5) -> list[ChatMessage]:
    """Fetch the last `limit` messages for a session in chronological order."""
    db = SessionLocal()
    try:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.timestamp.desc(), ChatMessage.id.desc())
            .limit(limit)
            .all()
        )
        return list(reversed(messages))
    finally:
        db.close()


def clear_chat_history(session_id: str) -> int:
    """Delete all messages for a given session and return the deleted row count."""
    db = SessionLocal()
    try:
        deleted = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .delete()
        )
        db.commit()
        return deleted
    finally:
        db.close()


def list_sessions() -> list[str]:
    """Return distinct session IDs ordered by most recent activity."""
    db = SessionLocal()
    try:
        rows = (
            db.query(ChatMessage.session_id)
            .group_by(ChatMessage.session_id)
            .order_by(func.max(ChatMessage.id).desc())
            .all()
        )
        return [row[0] for row in rows]
    finally:
        db.close()
