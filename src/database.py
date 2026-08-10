from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base
import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# This is the master blueprint that our table classes will inherit from
Base = declarative_base()

class ChatMessage(Base):
    # This dictates the actual name of the table in the SQL database
    __tablename__ = "chat_history"
    
    # Every row needs a unique ID
    id = Column(Integer, primary_key=True, index=True)
    
    # YOUR CODE HERE: Define a String column named 'session_id' and set index=True for fast lookups.
    session_id = Column(String, index = True)
    
    # YOUR CODE HERE: Define a String column named 'user_query'
    user_query = Column(String)
    # YOUR CODE HERE: Define a String column named 'ai_response'
    ai_response = Column(String)
    # This automatically records exactly when the message was sent
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

engine = create_engine("sqlite:///chat_memory.db")

Base.metadata.create_all(bind = engine)

SessionLocal = sessionmaker(bind = engine)

def save_message(session_id, user_query, ai_response):

    db = SessionLocal()
    msg = ChatMessage(session_id = session_id, user_query = user_query, ai_response = ai_response)
    db.add(msg)
    db.commit()
    db.close()
    
    
def get_chat_history(session_id, limit=5):
    """Fetches the last 'limit' messages for a given session."""
    db = SessionLocal()
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.timestamp.desc()).limit(limit).all()
    db.close()
    return messages
    


    # Filter by session_id using .filter(ChatMessage.session_id == session_id)
    # Order by timestamp using .order_by(ChatMessage.timestamp.desc())
    # Limit results using .limit(limit)
    # Call .all() at the end to execute the query
    # YOUR CODE HERE: db.close() and return the messages


