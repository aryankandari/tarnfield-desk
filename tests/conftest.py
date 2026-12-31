"""Tests use a real Postgres database named by TEST_DATABASE_URL, and empty it first."""
import os

import psycopg
import pytest

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost/tarnfield_test")
os.environ.update(DEMO_PASSCODE="test", SESSION_SECRET="test-only", SECURE_COOKIES="0", MODEL_KEY="", LANGSMITH_API_KEY="", FRESH_RUNS_PER_DAY="1000")

from fastapi.testclient import TestClient  # noqa: E402

from app import agents, main  # noqa: E402
from app.web import actions  # noqa: E402
from tests import fake_agents  # noqa: E402


@pytest.fixture(scope="session")
def _app():
    assert "test" in os.environ["DATABASE_URL"].rsplit("/", 1)[1], "The test database's name must contain 'test'."
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    with TestClient(main.app) as client:
        yield client


@pytest.fixture
def desk(_app, monkeypatch):
    """The running app with stand-in agents. Background work runs at once, so tests don't wait."""
    monkeypatch.setattr(agents, "read_submission", fake_agents.read_submission)
    monkeypatch.setattr(agents, "review_submission", fake_agents.review_submission)
    monkeypatch.setattr(actions, "in_background", lambda work, *args: work(*args))
    _app.cookies.clear()
    _app.post("/sign-in", data={"person": "asha", "passcode": "test"})
    return Desk(_app)


class Desk:
    def __init__(self, client):
        self.client = client

    def be(self, person):
        self.client.post("/switch", data={"person": person})

    def fresh(self, case_id):
        """A new run of a sample, read and waiting for the assistant."""
        from app.storage import db
        submission_id = db.add_submission(case_id)
        self.do(submission_id, "read")
        return submission_id

    def ready(self, case_id):
        submission_id = self.fresh(case_id)
        self.be("asha")
        self.do(submission_id, "confirm")
        return submission_id

    def do(self, submission_id, action, **data):
        response = self.client.post(f"/submissions/{submission_id}/{action}", data=data)
        assert response.status_code == 200, response.text
        return response.text

    def status(self, submission_id):
        from app.storage import db
        return db.submission(submission_id)["status"]
