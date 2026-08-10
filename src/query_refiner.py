from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

def build_refiner_chain(llm):
    # 1. The Prompt Robot: We give it explicit instructions to act as a re-phraser.
    prompt = ChatPromptTemplate.from_template(
        "Given the following chat history and a follow-up question, rephrase the follow-up question to be a standalone question.\n"
        "Chat History: {chat_history}\n"
        "Follow-Up Question: {question}\n"
        "Standalone Question:"
    )
    
    # 2. The Output Robot
    output_parser = StrOutputParser()
    
    # 3. Chain them together!
    # YOUR CODE HERE: Using the | operator, chain the prompt, the llm, and the output_parser

    refiner_chain = prompt|llm|output_parser
    
    return refiner_chain

