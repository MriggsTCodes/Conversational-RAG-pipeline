from langchain_classic.chains import create_sql_query_chain
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate


def build_sql_chain(llm, db_uri="sqlite:///company_data.db"):
    # 1. Connect to the live SQL database using LangChain's utility
    db = SQLDatabase.from_uri(db_uri)
    # 2. The Prompt Robot: Notice we pass in {table_info}. 
    # The LangChain SQLDatabase object automatically injects the table schemas here!
    prompt = ChatPromptTemplate.from_template(
        "You are a SQLite expert. Given an input question, create a syntactically correct SQLite query to run.\n"
        "Return at most {top_k} results\n"
        "Here is the table info: {table_info}\n"
        "Question: {input}\n"
        "SQL Query:"
    )
    
    # 3. Build the SQL chain 
    # YOUR CODE HERE: Call create_sql_query_chain() and pass it the 3 required arguments: the llm, the db, and your prompt.
    sql_chain = create_sql_query_chain(llm , db, prompt)
    
    return sql_chain

