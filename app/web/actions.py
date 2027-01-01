"""The buttons. Each action is checked here on the server, then handed to the waiting run."""
import threading
import uuid

from fastapi import APIRouter, Form, Request

from .. import domain
from ..domain import Fact
from ..settings import FRESH_RUNS_PER_DAY
from ..storage import db
from ..workflow import flow
from .common import back, find, signed_in

router = APIRouter()


def short(text: str, what: str, most: int) -> str:
    """The text without spaces around it, or an error a person can act on when it is too long."""
    if len(text.strip()) > most:
        raise ValueError(f"{what} is too long. Keep it under {most:,} characters.")
    return text.strip()


def in_background(work, *args):
    threading.Thread(target=work, args=args, daemon=True).start()


@router.post("/submissions/{submission_id}/read")
def read_files(request: Request, submission_id: str):
    """Starts the agents, or tries again after a failure."""
    person = signed_in(request)
    find(submission_id)
    try:
        domain.check_assistant(person)
    except domain.NotAllowed as problem:
        return back(request, submission_id, str(problem))
    if db.claim(submission_id, ("new", "failed")):
        in_background(flow.start, submission_id)
    return back(request, submission_id)


@router.post("/submissions/{submission_id}/again")
def run_again(request: Request, submission_id: str):
    """A fresh run of the same files. The earlier run and its record stay."""
    person, row = signed_in(request), find(submission_id)
    try:
        domain.check_assistant(person)
        if db.fresh_runs_today() >= FRESH_RUNS_PER_DAY:
            raise domain.NotAllowed("Today's limit on fresh runs has been reached.")
    except domain.NotAllowed as problem:
        return back(request, submission_id, str(problem))
    new_id = db.add_submission(row["case_id"])
    db.claim(new_id, ("new",))
    in_background(flow.start, new_id)
    return back(request, new_id)


@router.post("/submissions/{submission_id}/facts")
async def change_facts(request: Request, submission_id: str):
    person, row, form = signed_in(request), find(submission_id), await request.form()
    facts = flow.facts_of(flow.state_of(submission_id))
    typed = {k[6:]: str(v).strip() for k, v in form.items() if k.startswith("value:") and str(v).strip()}
    if form.get("key") and str(form.get("new_value", "")).strip():
        typed[str(form["key"])] = str(form["new_value"]).strip()
    try:
        domain.check_assistant(person)
        source = short(str(form.get("source", "")), "Where it came from", 200)
        quote = short(str(form.get("quote", "")), "The quote", 500)
        if not typed:
            raise ValueError("Type at least one value.")
        if "no_claims" in typed and any(k.startswith("claim_") for k in typed):
            raise ValueError("Enter the claims or tick that there were none, not both.")
        if not source:
            raise ValueError("Say where the answer came from.")
        added = []
        for key, value in typed.items():
            name, _, item = key.partition("#")
            if name not in domain.LABELS or (item and not item.isdecimal()):
                raise ValueError("That fact isn't one this page can change.")
            added.append(Fact(fact=name, item=int(item or 0), value=domain.parse(name, value), file=source,
                              quote=quote, by=person["name"]).model_dump())
    except (ValueError, domain.NotAllowed) as problem:
        return back(request, submission_id, str(problem))
    return act(request, row, person, ("needs checking", "waiting on broker"), {"action": "correct", "facts": added})


@router.post("/submissions/{submission_id}/ask")
def ask_broker(request: Request, submission_id: str, email: str = Form("")):
    person, row = signed_in(request), find(submission_id)
    try:
        domain.check_assistant(person)
        email = short(email, "The email", 5000)
    except (ValueError, domain.NotAllowed) as problem:
        return back(request, submission_id, str(problem))
    return act(request, row, person, ("needs checking",), {"action": "ask", "email": email})


@router.post("/submissions/{submission_id}/confirm")
def confirm(request: Request, submission_id: str):
    person, row = signed_in(request), find(submission_id)
    try:
        domain.check_assistant(person)
        if flow.state_of(submission_id).get("gaps"):
            raise domain.NotAllowed("Settle the open items before confirming the facts.")
    except domain.NotAllowed as problem:
        return back(request, submission_id, str(problem))
    return act(request, row, person, ("needs checking", "waiting on broker"), {"action": "confirm"}, background=True)


@router.post("/submissions/{submission_id}/decide")
def decide(request: Request, submission_id: str, choice: str = Form(""), reason: str = Form(""), refer_to: str = Form("")):
    person, row, state = signed_in(request), find(submission_id), flow.state_of(submission_id)
    if row["status"] not in ("ready to decide", "referred", "decided"):
        return back(request, submission_id, "This submission isn't ready for a decision.")
    try:
        reason = short(reason, "The reason", 2000)
        domain.check_decision(person, row["status"], state, flow.facts_of(state), choice, reason, refer_to)
    except (ValueError, domain.NotAllowed) as problem:
        return back(request, submission_id, str(problem))
    action = "return" if choice == "return" else "decide"
    return act(request, row, person, (row["status"],), {"action": action, "choice": choice, "reason": reason,
                                                        "refer_to": refer_to if choice == "refer" else ""})


@router.post("/submissions/{submission_id}/feedback")
def feedback(request: Request, submission_id: str, helpful: str = Form(""), problem: str = Form(""), note: str = Form("")):
    person, row = signed_in(request), find(submission_id)
    try:
        domain.check_feedback(person, row["status"], flow.state_of(submission_id))
        note = short(note, "The note", 500)
        if helpful not in ("yes", "no"):
            raise ValueError("Choose helpful or not helpful.")
        if helpful == "no" and problem not in domain.PROBLEMS:
            raise ValueError("Say what was wrong with the suggestion.")
    except (ValueError, domain.NotAllowed) as refused:
        return back(request, submission_id, str(refused))
    flow.give_feedback(submission_id, person, helpful == "yes", problem if helpful == "no" else "", note if helpful == "no" else "")
    return back(request, submission_id)


def act(request, row, person, allowed, answer, background=False):
    """Hands a person's action to the waiting run. Only the first of two at once gets through."""
    if not db.claim(row["id"], allowed):
        return back(request, row["id"], "Someone else has just acted on this submission. Here is where it stands now.")
    answer = {**answer, "event_id": uuid.uuid4().hex, "actor": person["name"], "role": person["title"]}
    if background:
        in_background(flow.resume, row["id"], answer)
    else:
        flow.resume(row["id"], answer)
    return back(request, row["id"])
