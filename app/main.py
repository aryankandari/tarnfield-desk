"""The web app: a queue, a submission page and the actions people take on them."""
import hmac
import json
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import date, timezone
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from . import authority, checks, config, db, files, flow
from .models import Fact

HERE = Path(__file__).parent
if not config.PASSCODE or not config.SESSION_SECRET:
    raise RuntimeError("Set DEMO_PASSCODE and SESSION_SECRET before starting the app.")


@asynccontextmanager
async def lifespan(_):
    db.set_up()
    flow.set_up()
    yield
    db.pool.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SessionMiddleware, secret_key=config.SESSION_SECRET, same_site="lax", https_only=config.SECURE_COOKIES)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(HERE / "templates")
templates.env.globals.update(show=checks.show, labels=checks.LABELS, people=config.PEOPLE)
templates.env.filters["short_date"] = lambda d: f"{date.fromisoformat(d):%b} {date.fromisoformat(d).day}" if d else "Not settled"


def nice_time(at) -> str:
    """Postgres answers in the server's own time zone, so convert before calling it UTC."""
    at = at.astimezone(timezone.utc)
    return f"{at:%b} {at.day}, {at.year}, {at:%H:%M} UTC"


templates.env.filters["nice_time"] = nice_time

STATUSES = ["ready to decide", "referred", "needs checking", "waiting on broker", "working", "failed", "new", "decided"]


class SignInNeeded(Exception):
    pass


@app.exception_handler(SignInNeeded)
async def to_sign_in(request, _):
    return RedirectResponse("/sign-in", 303)


@app.exception_handler(HTTPException)
async def plain_error(request, error):
    return templates.TemplateResponse(request, "message.html", {"person": None, "text": error.detail}, status_code=error.status_code)


def signed_in(request: Request) -> dict:
    person = config.PEOPLE.get(request.session.get("person", ""))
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


def in_background(work, *args):
    threading.Thread(target=work, args=args, daemon=True).start()


# ---- Signing in ----

@app.get("/health")
def health():
    return {"ok": True}


@app.get("/sign-in", response_class=HTMLResponse)
def sign_in_page(request: Request):
    return templates.TemplateResponse(request, "sign_in.html", {"person": None, "unlocked": request.session.get("unlocked"), "problem": ""})


@app.post("/sign-in")
def sign_in(request: Request, person: str = Form(""), passcode: str = Form("")):
    if not request.session.get("unlocked"):
        if not hmac.compare_digest(passcode.strip().encode(), config.PASSCODE.encode()):
            return templates.TemplateResponse(request, "sign_in.html",
                                              {"person": None, "unlocked": False, "problem": "That passcode isn't right."}, status_code=403)
        request.session["unlocked"] = True
    if person not in config.PEOPLE:
        return RedirectResponse("/sign-in", 303)
    request.session["person"] = person
    return RedirectResponse("/", 303)


@app.post("/switch")
def switch(request: Request, person: str = Form(...), next: str = Form("/")):
    signed_in(request)
    if person in config.PEOPLE:
        request.session["person"] = person
    # Only paths inside this app.
    return RedirectResponse(next if next.startswith("/submissions/") else "/", 303)


# ---- Pages ----

@app.get("/", response_class=HTMLResponse)
def queue(request: Request):
    person = signed_in(request)
    rows = []
    for row in db.latest_submissions():
        state = flow.state_of(row["id"])
        facts = flow.facts_of(state) if state.get("facts") else None
        rows.append({**row, "facts": facts, "name": (facts and facts.get("insured_name")) or row["case_id"][3:].replace("-", " ").title(),
                     "gaps": state.get("gaps") or [], "flagged": state.get("flagged") or [], "referred_to": state.get("referred_to"),
                     "decision": state.get("decision")})
    rows.sort(key=lambda r: STATUSES.index(r["status"]))
    return templates.TemplateResponse(request, "queue.html", {"person": person, "rows": rows})


@app.get("/submissions/{submission_id}", response_class=HTMLResponse)
def submission_page(request: Request, submission_id: str):
    person, row = signed_in(request), find(submission_id)
    state = flow.state_of(submission_id)
    facts = flow.facts_of(state) if state.get("facts") else None
    page = {"person": person, "row": row, "state": state, "facts": facts, "problem": request.session.pop("problem", ""),
            "whole": checks.WHOLE, "record": db.record_of(submission_id),
            "runs": db.runs_of(row["case_id"]), "known_files": [f["name"] for f in state.get("files", [])], "replies": []}
    if facts:
        page["email"] = checks.broker_email(facts, state["gaps"]) if state["gaps"] else ""
        page["refer_options"] = authority.higher_authority(facts)
        page["no_quote"] = authority.why_no_quote(state, facts) if state.get("review") and not state.get("referred_to") else []
        page["copy_text"] = copy_text(facts, state)
        if state["asked_broker"]:
            page["replies"] = [d.name for d in files.reply_files(row["case_id"])]
    return templates.TemplateResponse(request, "submission.html", page)


@app.get("/submissions/{submission_id}/status")
def status(request: Request, submission_id: str):
    signed_in(request)
    return {"status": find(submission_id)["status"]}


@app.get("/submissions/{submission_id}/record.json")
def record_file(request: Request, submission_id: str):
    signed_in(request)
    lines = json.loads(json.dumps(db.record_of(submission_id), default=str))
    return JSONResponse(lines, headers={"Content-Disposition": f'attachment; filename="record-{find(submission_id)["id"]}.json"'})


@app.get("/submissions/{submission_id}/files/{name}")
def broker_file(request: Request, submission_id: str, name: str):
    signed_in(request)
    path = files.path_for(find(submission_id)["case_id"], name)
    if path is None:
        raise HTTPException(404, "There is no file with this name.")
    return FileResponse(path, filename=name, content_disposition_type="inline")


def copy_text(facts: checks.Facts, state: dict) -> str:
    """The checked facts as plain lines, for pasting into the policy system."""
    lines = [f"{checks.LABELS[k]}: {checks.show(k, facts.get(k))}" for k in checks.WHOLE]
    for n in facts.locations:
        lines.append(f"Location {n}: " + "; ".join(checks.show(k, facts.get(f"{k}#{n}")) if k != "sprinklers" else
                     f"sprinklers {facts.get(f'{k}#{n}') or 'not found'}" for k in checks.PER_LOCATION))
    for n in facts.claims:
        lines.append(f"Claim {n}: " + "; ".join(checks.show(k, facts.get(f"{k}#{n}")) for k in checks.PER_CLAIM))
    if not facts.claims:
        lines.append("Claims: none in the last five years" if facts.get("no_claims") else "Claims: not found")
    if state.get("decision"):
        made = state["decision"]
        lines.append(f"Decision: {made['choice']} by {made['actor']}. {made['reason']}")
    return "\n".join(lines)


# ---- Actions ----

@app.post("/submissions/{submission_id}/read")
def read_files(request: Request, submission_id: str):
    """Starts the agents, or tries again after a failure."""
    signed_in(request)
    find(submission_id)
    if db.claim(submission_id, ("new", "failed")):
        in_background(flow.start, submission_id)
    return back(request, submission_id)


@app.post("/submissions/{submission_id}/again")
def run_again(request: Request, submission_id: str):
    """A fresh run of the same files. The earlier run and its record stay."""
    signed_in(request)
    new_id = db.add_submission(find(submission_id)["case_id"])
    db.claim(new_id, ("new",))
    in_background(flow.start, new_id)
    return back(request, new_id)


@app.post("/submissions/{submission_id}/facts")
async def change_facts(request: Request, submission_id: str):
    person, row, form = signed_in(request), find(submission_id), await request.form()
    facts = flow.facts_of(flow.state_of(submission_id))
    source, quote = str(form.get("source", "")).strip(), str(form.get("quote", "")).strip()
    typed = {k[6:]: str(v).strip() for k, v in form.items() if k.startswith("value:") and str(v).strip()}
    if form.get("key") and str(form.get("new_value", "")).strip():
        typed[str(form["key"])] = str(form["new_value"]).strip()
    try:
        authority.check_assistant(person)
        if not typed:
            raise ValueError("Type at least one value.")
        if "no_claims" in typed and any(k.startswith("claim_") for k in typed):
            raise ValueError("Enter the claims or tick that there were none, not both.")
        if not source:
            raise ValueError("Say where the answer came from.")
        added = []
        for key, value in typed.items():
            name, _, item = key.partition("#")
            if name not in checks.LABELS or (item and not item.isdecimal()):
                raise ValueError("That fact isn't one this page can change.")
            added.append(Fact(fact=name, item=int(item or 0), value=checks.parse(name, value), file=source,
                              quote=quote, by=person["name"]).model_dump())
    except (ValueError, authority.NotAllowed) as problem:
        return back(request, submission_id, str(problem))
    return act(request, row, person, ("needs checking", "waiting on broker"), {"action": "correct", "facts": added})


@app.post("/submissions/{submission_id}/ask")
def ask_broker(request: Request, submission_id: str, email: str = Form("")):
    person, row = signed_in(request), find(submission_id)
    try:
        authority.check_assistant(person)
    except authority.NotAllowed as problem:
        return back(request, submission_id, str(problem))
    return act(request, row, person, ("needs checking",), {"action": "ask", "email": email})


@app.post("/submissions/{submission_id}/confirm")
def confirm(request: Request, submission_id: str):
    person, row = signed_in(request), find(submission_id)
    try:
        authority.check_assistant(person)
        if flow.state_of(submission_id).get("gaps"):
            raise authority.NotAllowed("Settle the open items before confirming the facts.")
    except authority.NotAllowed as problem:
        return back(request, submission_id, str(problem))
    return act(request, row, person, ("needs checking", "waiting on broker"), {"action": "confirm"}, background=True)


@app.post("/submissions/{submission_id}/decide")
def decide(request: Request, submission_id: str, choice: str = Form(""), reason: str = Form(""), refer_to: str = Form("")):
    person, row, state = signed_in(request), find(submission_id), flow.state_of(submission_id)
    if row["status"] not in ("ready to decide", "referred", "decided"):
        return back(request, submission_id, "This submission isn't ready for a decision.")
    try:
        authority.check_decision(person, row["status"], state, flow.facts_of(state), choice, reason, refer_to)
    except authority.NotAllowed as problem:
        return back(request, submission_id, str(problem))
    action = "return" if choice == "return" else "decide"
    return act(request, row, person, (row["status"],), {"action": action, "choice": choice, "reason": reason.strip(),
                                                        "refer_to": refer_to if choice == "refer" else ""})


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
