import pytest

from taskboard import create_app
from taskboard.db import get_db


@pytest.fixture
def app(tmp_path):
    """A fresh app with its own empty database file for every test."""
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": str(tmp_path / "test.sqlite"),
            "SEED_DEMO_DATA": False,
            "CSRF_ENABLED": False,
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def query(app):
    """Run a SQL query against the test database and return all rows."""

    def run(sql, params=()):
        with app.app_context():
            return get_db().execute(sql, params).fetchall()

    return run
