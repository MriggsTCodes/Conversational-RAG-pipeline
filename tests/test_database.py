from src.database import (
    clear_chat_history,
    get_chat_history,
    list_sessions,
    save_message,
)


def test_save_and_get_history_chronological():
    save_message("s1", "First question", "First answer")
    save_message("s1", "Second question", "Second answer")
    save_message("s1", "Third question", "Third answer")

    history = get_chat_history("s1", limit=5)
    assert [m.user_query for m in history] == [
        "First question",
        "Second question",
        "Third question",
    ]


def test_get_chat_history_respects_limit():
    for idx in range(5):
        save_message("s-limit", f"Q{idx}", f"A{idx}")

    history = get_chat_history("s-limit", limit=2)
    assert [m.user_query for m in history] == ["Q3", "Q4"]


def test_sessions_are_isolated_and_clearable():
    save_message("alpha", "Alpha Q", "Alpha A")
    save_message("beta", "Beta Q", "Beta A")

    sessions = list_sessions()
    assert set(sessions) == {"alpha", "beta"}

    deleted = clear_chat_history("alpha")
    assert deleted == 1
    assert get_chat_history("alpha") == []
    assert len(get_chat_history("beta")) == 1
