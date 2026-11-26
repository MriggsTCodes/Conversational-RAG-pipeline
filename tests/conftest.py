import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import database  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_db(tmp_path):
    """Ensure every test runs against an isolated temporary SQLite database."""
    db_file = tmp_path / "test_chat_memory.db"
    database.configure_database(f"sqlite:///{db_file}")
    yield
    database.engine.dispose()
