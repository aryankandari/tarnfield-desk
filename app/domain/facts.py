"""All the facts of one submission together: which value to use, and what is missing or in conflict."""
from datetime import date

from ..settings import RULES
from .models import Fact
from .values import LABELS, PER_CLAIM, PER_LOCATION, WHOLE, WORDING_VARIES, show


class Facts:
    """All mentions of each fact, and the one value to use when they agree."""

    def __init__(self, facts: list[Fact]):
        self.mentions: dict[str, list[Fact]] = {}
        # The application is the main form, so its wording comes first.
        for fact in sorted(facts, key=lambda f: f.file != "application.pdf"):
            self.mentions.setdefault(fact.key, []).append(fact)
        self.locations = sorted({f.item for f in facts if f.fact in PER_LOCATION and f.item})
        self.claims = sorted({f.item for f in facts if f.fact in PER_CLAIM and f.item})

    def current(self, key: str) -> list[Fact]:
        """A person's latest entry replaces what the reader found. The record keeps both."""
        found = self.mentions.get(key, [])
        typed = [f for f in found if f.by != "Reader agent"]
        return typed[-1:] or found

    def disagree(self, key: str) -> bool:
        name = key.split("#")[0]
        return name not in WORDING_VARIES and len({f.value.casefold() for f in self.current(key)}) > 1

    def get(self, key: str) -> str | None:
        """The value, or None when it is missing or the files disagree."""
        found = self.current(key)
        return None if not found or self.disagree(key) else found[0].value

    def number(self, key: str) -> int | None:
        value = self.get(key)
        return None if value is None else int(value)

    def name_of(self, key: str) -> str:
        name, _, item = key.partition("#")
        if not item:
            return LABELS[name]
        if name in PER_CLAIM:
            return f"{LABELS[name]} of claim {item}"
        return f"{LABELS[name]}, {self.get(f'place#{item}') or f'location {item}'}"

    def locations_sum(self) -> int | None:
        values = [self.number(f"insured_value#{n}") for n in self.locations]
        return sum(values) if values and None not in values else None

    def sources_of_location(self, n: int) -> list[tuple[str, list[str], list[str]]]:
        """For one location: each source, the cells or pages used, and any words quoted from it."""
        sources: dict[str, tuple[list, list]] = {}
        for name in PER_LOCATION:
            for fact in self.current(f"{name}#{n}"):
                places, quotes = sources.setdefault(fact.file, ([], []))
                place = fact.where.split("!")[-1]
                if place and place not in places:
                    places.append(place)
                if fact.quote and "!" not in fact.where and fact.quote not in quotes:
                    quotes.append(fact.quote)
        return [(file, *found) for file, found in sources.items()]

    def total(self) -> int | None:
        """The total to test rules with. None unless the stated total matches the locations."""
        stated = self.number("stated_total")
        return stated if stated is not None and stated == self.locations_sum() else None

    def recent_claims(self) -> list[int] | None:
        """Amounts paid on claims in the years the guide counts, before the submission, or None if unknown."""
        received = self.get("received_date")
        if not self.claims:
            return [] if self.get("no_claims") else None
        paid = []
        for n in self.claims:
            when, amount = self.get(f"claim_date#{n}"), self.number(f"claim_paid#{n}")
            if when is None or amount is None or received is None:
                return None
            start = date.fromisoformat(received)
            start = start.replace(year=start.year - RULES["claims"]["years"], day=min(start.day, 28))
            if date.fromisoformat(when) >= start:
                paid.append(amount)
        return paid

    def days_to_start(self) -> int | None:
        received, start = self.get("received_date"), self.get("start_date")
        if received is None or start is None:
            return None
        return (date.fromisoformat(start) - date.fromisoformat(received)).days


def find_gaps(facts: Facts, rejected: list[dict]) -> list[dict]:
    """Everything that must be settled before a rule can be relied on."""
    gaps = []
    needed = list(WHOLE)
    needed += [f"{name}#{n}" for n in facts.locations for name in PER_LOCATION]
    needed += [f"{name}#{n}" for n in facts.claims for name in PER_CLAIM]
    for key in needed:
        if facts.disagree(key):
            gaps.append({"kind": "conflict", "key": key, "label": facts.name_of(key), "note": "",
                         "values": [_mention(f) for f in facts.current(key)]})
        elif not facts.current(key):
            name, _, item = key.partition("#")
            why = [r["why"] for r in rejected if r["fact"] == name and r["item"] == int(item or 0)]
            note = f"The reader gave a value that failed a check: {why[0]}" if why else ""
            gaps.append({"kind": "missing", "key": key, "label": facts.name_of(key), "note": note, "values": []})
    if not facts.locations:
        gaps.append({"kind": "missing", "key": "place#1", "label": "Locations and values", "note": "", "values": []})
    if not facts.claims and not facts.get("no_claims"):
        gaps.append({"kind": "missing", "key": "no_claims", "label": "Claims history", "note": "", "values": []})

    added, stated = facts.locations_sum(), facts.current("stated_total")
    already = any(g["key"] == "stated_total" for g in gaps)
    if added is not None and stated and not already and int(stated[0].value) != added:
        gaps.append({"kind": "conflict", "key": "stated_total", "label": LABELS["stated_total"], "note": "",
                     "values": [_mention(stated[0]), {"value": f"${added:,}", "source": "the locations added up"}]})
    return gaps


def _mention(fact: Fact) -> dict:
    return {"value": show(fact.fact, fact.value), "source": f"{fact.file}, {fact.where}" if fact.where else fact.file}
