"""Protections around every request: who is asking, how much they send, and what the browser may do."""
import time
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.responses import PlainTextResponse

from ..settings import SECURE_COOKIES, SIGN_IN_TRIES

MOST_BYTES = 100_000
WINDOW = 600  # seconds

# Only this site's own scripts and styles run, and no other site can show these pages in a frame.
PAGE_POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
               "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")


def problem_with(request: Request) -> tuple[int, str] | None:
    if request.method != "POST":
        return None
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.headers.get("host"):
        return 403, "This request came from another site."
    size = request.headers.get("content-length", "0")
    if "transfer-encoding" in request.headers or not size.isdecimal() or int(size) > MOST_BYTES:
        return 413, "That is too much text to send."
    return None


async def protect(request: Request, call_next):
    problem = problem_with(request)
    response = PlainTextResponse(problem[1], problem[0]) if problem else await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    if response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Content-Security-Policy"] = PAGE_POLICY
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
    if SECURE_COOKIES:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


# Wrong passcodes by address. Kept in memory, which is enough for one copy of the app.
_wrong: dict[str, list[float]] = {}


def address(request: Request) -> str:
    """Railway puts the visitor's address in X-Real-IP."""
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "unknown")


def too_many_tries(request: Request) -> bool:
    since = time.monotonic() - WINDOW
    for who in list(_wrong):
        _wrong[who] = [at for at in _wrong[who] if at > since]
        if not _wrong[who]:
            del _wrong[who]
    return len(_wrong.get(address(request), [])) >= SIGN_IN_TRIES


def note_wrong_try(request: Request):
    _wrong.setdefault(address(request), []).append(time.monotonic())
