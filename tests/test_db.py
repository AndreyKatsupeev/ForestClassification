import os
import pytest
from src import db

@pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"),reason="Нужна отдельная тестовая PostgreSQL")
def test_real_database_layers(monkeypatch):
    import psycopg
    monkeypatch.setenv("DATABASE_URL",os.environ["TEST_DATABASE_URL"])
    db.main()
    with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as conn:
        counts=[conn.execute(f'SELECT count(*) FROM {s}.observations').fetchone()[0] for s in ["raw","cleaned","features"]]
        assert counts==[581012]*3
        assert conn.execute("SELECT count(*) FROM features.observations WHERE split='test'").fetchone()[0]==116203
