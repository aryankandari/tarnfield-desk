"""The review agent. It has no tools and never sees the broker's files."""
from langsmith import traceable

from ..domain import CallInfo, Facts, Review, defang, show
from ..settings import GUIDE_FILE, RULES
from . import client


@traceable(name="Review agent")
def review_submission(facts: Facts) -> tuple[Review, CallInfo]:
    """Review agent: confirmed facts and the guide in, an opinion out.

    It never sees the broker's files, so words planted in a covering note can't reach it as a letter would.
    It also isn't told the code's rule results, so the two can be compared.
    """
    lines = [f"{key}: {defang(show(key.split('#')[0], facts.get(key)))}" for key in facts.mentions if facts.get(key)]
    paid = facts.recent_claims() or []
    figures = [
        f"Insured values added up: ${facts.locations_sum():,}",
        f"Claims in the last {RULES['claims']['years']} years: {len(paid)}, with ${sum(paid):,} paid in total",
        f"Days from received to start: {facts.days_to_start()}",
    ]
    content = (f"<guide>\n{GUIDE_FILE.read_text()}\n</guide>\n\n<facts>\n" + "\n".join(lines) +
               "\n</facts>\n\n<figures>\n" + "\n".join(figures) + "\n</figures>")
    return client.ask("Review agent", "review", content, Review)
