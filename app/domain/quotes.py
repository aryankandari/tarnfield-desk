"""Does each quote really appear in the file, and does it support the value?"""
import re
from datetime import date

from .guardrails import defang
from .models import Document, Fact, ReadFact
from .values import DATES, MONEY, PER_CLAIM, PER_LOCATION, parse


def _flat(text: str) -> str:
    return " ".join(defang(text).split()).casefold()


def find_quote(documents: list[Document], file: str, where: str, quote: str) -> str | None:
    """The label of the piece that holds the quote, or None if it isn't there or could be in several."""
    document = next((d for d in documents if d.name == file), None)
    if document is None or not quote.strip():
        return None
    holds = [label for label, text in document.pieces.items() if _flat(quote) in _flat(text)]
    named = where.strip().strip("[]")
    if named in holds:
        return named
    # The named piece is wrong. Use another only if there is no doubt which one: "Yes" is in many cells.
    return holds[0] if len(holds) == 1 else None


def quote_supports(fact: str, value: str, quote: str) -> bool:
    """Whether the quoted words actually contain the value."""
    if fact in MONEY or fact == "year_built":
        return value in re.findall(r"\d+", quote.replace(",", ""))
    if fact in DATES:
        day = date.fromisoformat(value)
        forms = (value, f"{day:%B} {day.day}, {day.year}", f"{day:%b} {day.day}, {day.year}")
        return any(re.search(rf"(?<!\d){re.escape(_flat(f))}(?!\d)", _flat(quote)) for f in forms)
    if fact == "sprinklers":
        return _flat(quote) == value or "sprinkler" in _flat(quote)
    if fact == "no_claims":
        return "claim" in _flat(quote)
    return _flat(value) in _flat(quote)


def verify(read: list[ReadFact], documents: list[Document]) -> tuple[list[Fact], list[dict]]:
    """Splits the reader's facts into those the files support and those they don't."""
    kept, rejected = [], []

    def reject(found, why):
        rejected.append({**found.model_dump(), "why": why})

    for found in read:
        label = find_quote(documents, found.file, found.where, found.quote)
        if label is None:
            reject(found, "The quoted words are not in the file, or not where the reader said.")
            continue
        try:
            value = parse(found.fact, found.value)
        except ValueError as problem:
            reject(found, str(problem))
            continue
        if not quote_supports(found.fact, value, found.quote):
            reject(found, "The quoted words don't show this value.")
            continue
        # There is one submission, so its facts need no number, whatever the reader wrote.
        item = found.item if found.fact in PER_LOCATION + PER_CLAIM else 0
        kept.append(Fact(**{**found.model_dump(), "item": item, "value": value, "where": label}))

    # In a spreadsheet, everything about one location must come from that location's row.
    rows = {f.item: _row(f) for f in kept if f.fact == "place" and _row(f)}
    for fact in [f for f in kept if f.fact in PER_LOCATION]:
        if _row(fact) and fact.item in rows and _row(fact) != rows[fact.item]:
            kept.remove(fact)
            reject(fact, "The value comes from another location's row.")
    return kept, rejected


def _row(fact: Fact) -> str | None:
    match = re.fullmatch(r".+![A-Z]+(\d+)", fact.where)
    return f"{fact.file}:{match[1]}" if match else None
