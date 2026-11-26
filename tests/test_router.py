from src.router import route_question


def test_sql_route_keywords():
    assert route_question("Show all tables in the database") == "sql_route"
    assert route_question("How many USERS are in Engineering?") == "sql_route"


def test_vector_route_keywords():
    assert route_question("Summarize the uploaded document") == "vector_route"
    assert route_question("What does the PDF say about policy?") == "vector_route"


def test_general_chat_route_fallback():
    assert route_question("Hello, who are you?") == "general_chat_route"
    assert route_question("Explain retrieval augmented generation") == "general_chat_route"


def test_sql_route_takes_precedence_over_vector():
    assert route_question("Find users mentioned in the document") == "sql_route"
