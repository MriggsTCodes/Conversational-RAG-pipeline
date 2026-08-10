def route_question(user_question: str) -> str:
    """
    Acts as a traffic cop. Reads the question and decides which chain to run.
    """
    
    # We convert the question to lowercase so it's easier to check
    question_lower = user_question.lower()
    
    # YOUR CODE HERE: 
    # 1. If the question contains the word "database" or "users", return the string "sql_route"
    if "database" in question_lower or "users" in question_lower:
        return "sql_route"
    
    # YOUR CODE HERE:
    # 2. If the question contains the word "document" or "pdf", return the string "vector_route"
    elif "document" in question_lower or "pdf" in question_lower:
        return "vector_route"
    
    # YOUR CODE HERE:
    # 3. If neither of those are true, return the string "general_chat_route"
    else:
        return "general_chat_route"
    pass
