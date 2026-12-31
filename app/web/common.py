"""What every page needs: templates, who is signed in, and going back with a message."""
from datetime import date, timezone
from pathlib import Path

from fastapi import Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException

from .. import domain
from ..settings import PEOPLE, RULES
from ..storage import db

HERE = Path(__file__).parent


def nice_time(at) -> str:
    """Postgres answers in the server's own time zone, so convert before calling it UTC."""
    at = at.astimezone(timezone.utc)
    return f"{at:%b} {at.day}, {at.year}, {at:%H:%M} UTC"


templates = Jinja2Templates(HERE / "templates")
templates.env.globals.update(show=domain.show, labels=domain.LABELS, people=PEOPLE, claims_years=RULES["claims"]["years"])
templates.env.filters["short_date"] = lambda d: f"{date.fromisoformat(d):%b} {date.fromisoformat(d).day}" if d else "Not settled"
templates.env.filters["nice_time"] = nice_time


class SignInNeeded(Exception):
    pass


def signed_in(request: Request) -> dict:
    person = PEOPLE.get(request.session.get("person", ""))
    if not person:
        raise SignInNeeded()
    return person


def find(submission_id: str) -> dict:
    row = db.submission(submission_id)
    if row is None:
        raise HTTPException(404, "There is no submission at this address.")
    return row


def back(request: Request, submission_id: str, problem: str = ""):
    if problem:
        request.session["problem"] = problem
    return RedirectResponse(f"/submissions/{submission_id}", 303)
