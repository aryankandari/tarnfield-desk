"""The pages people read: the queue, a submission, its files and its record."""
import json

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException

from .. import domain
from ..settings import RULES
from ..storage import db, files
from ..workflow import flow
from .common import find, signed_in, templates

router = APIRouter()
STATUSES = ["ready to decide", "referred", "needs checking", "waiting on broker", "working", "failed", "new", "decided"]


@router.get("/", response_class=HTMLResponse)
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


@router.get("/quality", response_class=HTMLResponse)
def quality(request: Request):
    """Counted from the record each time the page opens. Nothing is stored for it."""
    person = signed_in(request)
    return templates.TemplateResponse(request, "quality.html", {"person": person, "problems": domain.PROBLEMS, **domain.summarise(db.lines_for_quality())})


@router.get("/submissions/{submission_id}", response_class=HTMLResponse)
def submission_page(request: Request, submission_id: str):
    person, row = signed_in(request), find(submission_id)
    state = flow.state_of(submission_id)
    facts = flow.facts_of(state) if state.get("facts") else None
    page = {"person": person, "row": row, "state": state, "facts": facts, "problem": request.session.pop("problem", ""),
            "whole": domain.WHOLE, "record": db.record_of(submission_id),
            "problems": domain.PROBLEMS, "runs": db.runs_of(row["case_id"]), "known_files": [f["name"] for f in state.get("files", [])], "replies": []}
    if facts:
        page["email"] = domain.broker_email(facts, state["gaps"]) if state["gaps"] else ""
        page["refer_options"] = domain.higher_authority(facts)
        page["no_quote"] = domain.why_no_quote(state, facts) if state.get("review") and not state.get("referred_to") else []
        page["copy_text"] = copy_text(facts, state)
        if state["asked_broker"]:
            page["replies"] = [d.name for d in files.reply_files(row["case_id"])]
    return templates.TemplateResponse(request, "submission.html", page)


@router.get("/submissions/{submission_id}/status")
def status(request: Request, submission_id: str):
    signed_in(request)
    return {"status": find(submission_id)["status"]}


@router.get("/submissions/{submission_id}/record.json")
def record_file(request: Request, submission_id: str):
    signed_in(request)
    lines = json.loads(json.dumps(db.record_of(submission_id), default=str))
    return JSONResponse(lines, headers={"Content-Disposition": f'attachment; filename="record-{find(submission_id)["id"]}.json"'})


@router.get("/submissions/{submission_id}/files/{name}")
def broker_file(request: Request, submission_id: str, name: str):
    signed_in(request)
    path = files.path_for(find(submission_id)["case_id"], name)
    if path is None:
        raise HTTPException(404, "There is no file with this name.")
    return FileResponse(path, filename=name, content_disposition_type="inline")


def copy_text(facts: domain.Facts, state: dict) -> str:
    """The checked facts as plain lines, for pasting into the policy system."""
    lines = [f"{domain.LABELS[k]}: {domain.show(k, facts.get(k))}" for k in domain.WHOLE]
    for n in facts.locations:
        lines.append(f"Location {n}: " + "; ".join(domain.show(k, facts.get(f"{k}#{n}")) if k != "sprinklers" else
                     f"sprinklers {facts.get(f'{k}#{n}') or 'not found'}" for k in domain.PER_LOCATION))
    for n in facts.claims:
        lines.append(f"Claim {n}: " + "; ".join(domain.show(k, facts.get(f"{k}#{n}")) for k in domain.PER_CLAIM))
    if not facts.claims:
        lines.append(f"Claims: none in the last {RULES['claims']['years']} years" if facts.get("no_claims") else "Claims: not found")
    if state.get("decision"):
        made = state["decision"]
        lines.append(f"Decision: {made['choice']} by {made['actor']}. {made['reason']}")
    return "\n".join(lines)
