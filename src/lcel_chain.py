from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_core.output_parsers import StrOutputParser

# Assume we pass in a retriever (from our vector database) and an LLM model
def build_rag_chain(retriever, llm):
    
    # 1. The Prompt Robot: Tells the LLM how to behave
    prompt = ChatPromptTemplate.from_template(
        "Answer the question based only on the context:\nContext: {context}\nQuestion: {question}"
    )
    
    # 2. The Setup Robot: This runs two things at the EXACT same time!
    # It grabs the documents using the retriever, and passes the user's question through simultaneously.
    setup_and_retrieval = RunnableParallel(
        {"context": retriever, "question": RunnablePassthrough()}
    )
    
    # 3. The Output Robot: Cleans up the LLM's raw message into a standard python string
    output_parser = StrOutputParser()
    
    # YOUR CODE HERE: Chain the robots together in the correct assembly line order using the | operator!
    # Hint: Setup -> Prompt -> LLM -> Output Parser
    chain = setup_and_retrieval|prompt|llm|output_parser
    
    return chain
