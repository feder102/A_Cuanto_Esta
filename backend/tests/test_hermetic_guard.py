"""Los tests no pueden conectarse a una base real: el guardia de conftest.py lo impide."""
import pytest
from sqlalchemy import create_engine, text


def test_connecting_to_a_non_sqlite_database_is_blocked():
    engine = create_engine("postgresql://user:pass@localhost:5432/prod")

    with pytest.raises(RuntimeError, match="hermético"):
        engine.connect()


def test_sqlite_in_memory_still_works():
    with create_engine("sqlite://").connect() as conn:
        assert conn.execute(text("select 1")).scalar() == 1
