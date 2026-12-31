"""Signing in with the shared passcode, and switching between the made-up people."""
import hmac

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..settings import PASSCODE, PEOPLE
from . import security
from .common import signed_in, templates

router = APIRouter()


@router.get("/sign-in", response_class=HTMLResponse)
def sign_in_page(request: Request):
    return templates.TemplateResponse(request, "sign_in.html", {"person": None, "unlocked": request.session.get("unlocked"), "problem": ""})


@router.post("/sign-in")
def sign_in(request: Request, person: str = Form(""), passcode: str = Form("")):
    if not request.session.get("unlocked"):
        if security.too_many_tries(request):
            return templates.TemplateResponse(request, "sign_in.html", {
                "person": None, "unlocked": False, "problem": "Too many wrong passcodes. Try again in ten minutes."}, status_code=429)
        if not hmac.compare_digest(passcode.strip().encode(), PASSCODE.encode()):
            security.note_wrong_try(request)
            return templates.TemplateResponse(request, "sign_in.html",
                                              {"person": None, "unlocked": False, "problem": "That passcode isn't right."}, status_code=403)
        request.session["unlocked"] = True
    if person not in PEOPLE:
        return RedirectResponse("/sign-in", 303)
    request.session["person"] = person
    return RedirectResponse("/", 303)


@router.post("/switch")
def switch(request: Request, person: str = Form(...), next: str = Form("/")):
    signed_in(request)
    if person in PEOPLE:
        request.session["person"] = person
    # Only paths inside this app.
    return RedirectResponse(next if next.startswith("/submissions/") else "/", 303)
