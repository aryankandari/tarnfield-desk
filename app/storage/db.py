"""Everything that touches Postgres, apart from LangGraph's own tables for paused runs."""
import uuid
from pathlib import Path

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from ..settings import DATABASE_URL
from .files import case_ids

pool = ConnectionPool(DATABASE_URL, open=False, max_size=8,
                      kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row})


def _all(sql, *args):
    with pool.connection() as connection:
        return connection.execute(sql, args).fetchall()


def _run(sql, *args) -> int:
    with pool.connection() as connection:
        return connection.execute(sql, args).rowcount


def set_up():
    pool.open(wait=True)
    with pool.connection() as connection:
        connection.execute((Path(__file__).parent / "schema.sql").read_text(), prepare=False)
    present = {row["case_id"] for row in _all("SELECT DISTINCT case_id FROM submissions")}
    for case_id in case_ids():
        if case_id not in present:
            add_submission(case_id)
    # A restart cuts off any agent that was working. Its run is saved, so it can be tried again.
    _run("UPDATE submissions SET status = 'failed', error = 'The app restarted while an agent was working.' WHERE status = 'working'")


# ---- Submissions ----

def add_submission(case_id: str) -> str:
    submission_id = uuid.uuid4().hex[:8]
    _run("INSERT INTO submissions (id, case_id) VALUES (%s, %s)", submission_id, case_id)
    return submission_id


def submission(submission_id: str) -> dict | None:
    rows = _all("SELECT * FROM submissions WHERE id = %s", submission_id)
    return rows[0] if rows else None


def latest_submissions() -> list[dict]:
    return _all("SELECT DISTINCT ON (case_id) * FROM submissions ORDER BY case_id, created_at DESC")


def fresh_runs_today() -> int:
    """Runs started today for a sample that already had one."""
    return _all("SELECT count(*) AS n FROM submissions s WHERE created_at > now() - interval '1 day' AND EXISTS "
                "(SELECT 1 FROM submissions e WHERE e.case_id = s.case_id AND e.created_at < s.created_at)")[0]["n"]


def runs_of(case_id: str) -> list[dict]:
    return _all("SELECT * FROM submissions WHERE case_id = %s ORDER BY created_at DESC", case_id)


def set_status(submission_id: str, status: str, error: str = ""):
    _run("UPDATE submissions SET status = %s, error = %s WHERE id = %s", status, error, submission_id)


def claim(submission_id: str, allowed: tuple[str, ...]) -> bool:
    """Takes the submission for one action. If two people press at once, only the first gets it."""
    return _run("UPDATE submissions SET status = 'working', error = '' WHERE id = %s AND status = ANY(%s)",
                submission_id, list(allowed)) == 1


# ---- The record ----

def add_line(event_id: str, submission_id: str, actor: str, role: str, action: str, data: dict):
    _run("INSERT INTO record (event_id, submission_id, actor, role, action, data) VALUES (%s, %s, %s, %s, %s, %s) "
         "ON CONFLICT DO NOTHING", event_id, submission_id, actor, role, action, Jsonb(data))


def record_of(submission_id: str) -> list[dict]:
    return _all("SELECT * FROM record WHERE submission_id = %s ORDER BY id", submission_id)


def lines_for_quality() -> list[dict]:
    """The parts of every line that the quality page counts, oldest first."""
    return _all("SELECT r.id, r.submission_id, s.case_id, r.at, r.actor, r.action, data->'call' AS call, data->'decision' AS decision, "
                "data->'changes' AS changes, data->'feedback' AS feedback, "
                "CASE WHEN action = 'Read the files' THEN data->'facts' END AS facts, "
                "CASE WHEN action = 'Read the files' THEN data->'gaps' END AS gaps "
                "FROM record r JOIN submissions s ON s.id = r.submission_id ORDER BY r.id")


# ---- The daily limit on model calls ----

def model_calls_today() -> int:
    return _all("SELECT count(*) AS n FROM model_calls WHERE at > now() - interval '1 day'")[0]["n"]


def count_model_call(agent, model, input_tokens, output_tokens):
    _run("INSERT INTO model_calls (agent, model, input_tokens, output_tokens) VALUES (%s, %s, %s, %s)",
         agent, model, input_tokens, output_tokens)
