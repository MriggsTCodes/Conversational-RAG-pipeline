from fastapi import FastAPI
from pydantic import BaseModel
from langchain_ollama  import ChatOllama
from src.router import route_question
from src.database import save_message, get_chat_history
from src.ingestion import ingest_and_chunk_documents
from src.vector_store import store_documents, get_retriever
from src.lcel_chain import build_rag_chain
from src.query_refiner import build_refiner_chain
from src.n12sql import build_sql_chain


# Initialize the FastAPI web server
app = FastAPI()
llm = ChatOllama(model="llama3")
# Define the exact JSON structure we expect the user to send us
class ChatRequest(BaseModel):
    session_id: str
    question: str

# YOUR CODE HERE: 
# Use the @app.post() decorator to create an endpoint at the URL path "/chat"
@app.post("/chat")

def chat_endpoint(request: ChatRequest):
    # 1. Ask our Traffic Cop (the router) what to do with the question
    decision = route_question(request.question)
    
    # 2. Execute the correct path based on the router's decision!
    if decision == "sql_route":

        history = get_chat_history(request.session_id)
        history_text = "\n".join([f"User:{m.user_query}\nAI:{m.ai_response}" for m in history])
        search_query = request.question

        if history_text:
            refiner_chain = build_refiner_chain(llm)
            search_query = refiner_chain.invoke({"chat_history": history_text, "question": request.question})
        
        sql_chain = build_sql_chain(llm)
        sql_code = sql_chain.invoke({"question": search_query})
        save_message(request.session_id, request.question, sql_code)


        # (Later we will import and invoke build_sql_chain here)
        return {"reply": f"Here is the SQL code I gupenerate: {sql_code}"}
        
    elif decision == "vector_route":
        
        history = get_chat_history(request.session_id)
        history_text = "\n".join([f"User: {m.user_query}\nAI: {m.ai_response}" for m in history])     
        search_query = request.question

        if history_text :

            refiner_chain = build_refiner_chain(llm)  
            search_query = refiner_chain.invoke({"chat_history": history_text, "question": request.question})
            print(f"DEBUG: Vector Search Query is -> {search_query}")


        retriever = get_retriever()
        chain = build_rag_chain(retriever, llm)
        result = chain.invoke(search_query)
        save_message(request.session_id, request.question, result)
        # (Later we will import and invoke build_rag_chain here)
        return {"reply": result}
        
# Then update the else block inside chat_endpoint:
    else:
        # 1. Fetch the last 5 messages for this session
        history = get_chat_history(request.session_id)
        # YOUR CODE HERE: Call get_chat_history() with request.session_id

        # 2. Format the history into a readable string for the LLM
        history_text = "\n".join([f"User: {m.user_query}\nAI: {m.ai_response}" for m in history])

        # 3. Build the full prompt with memory
        full_prompt = f"Chat History:\n{history_text}\n\nNew Question: {request.question}"

        # 4. Ask the LLM
        response = llm.invoke(full_prompt)

        save_message(request.session_id, request.question, response.content)
        # 5. Save this exchange to the database
        # YOUR CODE HERE: Call save_message() with session_id, question, and response.content

        return {"reply": response.content}

# YOUR CODE HERE: 
# Use the @app.post() decorator to create an endpoint at the URL path "/upload"
# Use the @app.post() decorator to create an endpoint at the URL path "/upload"
@app.post("/upload")
def upload_endpoint():
    # 1. Chunk the documents in the data folder
    chunks = ingest_and_chunk_documents("data")
    
    # 2. Store them in the vector database
    store_documents(chunks)
    
    return {"status": f"Successfully uploaded and indexed {len(chunks)} chunks!"}
