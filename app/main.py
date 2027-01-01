"""Starts the app: its settings, its database and its pages."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from .domain import name_finder
from .settings import PASSCODE, SECURE_COOKIES, SESSION_SECRET
from .storage import db
from .web import actions, pages, security, sign_in
from .web.common import HERE, SignInNeeded, templates
from .workflow import flow

if not PASSCODE or not SESSION_SECRET:
    raise RuntimeError("Set DEMO_PASSCODE and SESSION_SECRET before starting the app.")


@asynccontextmanager
async def lifespan(_):
    name_finder()  # if it can't load, the app shouldn't start
    db.set_up()
    flow.set_up()
    yield
    db.pool.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, same_site="lax", https_only=SECURE_COOKIES,
                   max_age=12 * 3600)
app.middleware("http")(security.protect)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
for part in (sign_in, pages, actions):
    app.include_router(part.router)


@app.get("/health")
def health():
    return {"ok": True}


@app.exception_handler(SignInNeeded)
async def to_sign_in(request, _):
    return RedirectResponse("/sign-in", 303)


@app.exception_handler(HTTPException)
async def plain_error(request, error):
    return templates.TemplateResponse(request, "message.html", {"person": None, "text": error.detail}, status_code=error.status_code)
