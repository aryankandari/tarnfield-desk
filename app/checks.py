"""Plain code that checks what the reader found and tests the guide's rules. No model is used here.

1. verify    - does each quote really appear in the file, and does it support the value?
2. gaps      - what is missing, and where do two files disagree?
3. rules     - the eight guide rules, worked out from the facts.
4. suggest   - the guide's "which suggestion to make" list.
"""
import re
from datetime import date, datetime

from .config import UNDERWRITER_LIMIT
from .files import Document
from .models import Fact, ReadFact

LABELS = {
    "insured_name": "Insured name", "broker": "Broker", "business_type": "Business type",
    "cover_requested": "Cover requested", "received_date": "Date received", "start_date": "Start date",
    "stated_total": "Total insured value", "no_claims": "No claims statement",
    "place": "City and state", "insured_value": "Insured value", "year_built": "Year built",
    "sprinklers": "Sprinklers", "claim_date": "Date", "claim_cause": "Cause", "claim_paid": "Amount paid",
}
WHOLE = ["insured_name", "broker", "business_type", "cover_requested", "received_date", "start_date", "stated_total"]
PER_LOCATION = ["place", "insured_value", "year_built", "sprinklers"]
PER_CLAIM = ["claim_date", "claim_cause", "claim_paid"]
DATES, MONEY = {"received_date", "start_date", "claim_date"}, {"stated_total", "insured_value", "claim_paid"}

# Files word these differently without disagreeing ("a commercial printer", "Commercial printing"),
# so the application's wording is used and no conflict is raised.
WORDING_VARIES = {"broker", "business_type", "cover_requested", "claim_cause", "received_date"}


# ---- Values ----

def parse(fact: str, text: str) -> str:
    """Turns a value into one standard form, or raises ValueError with a message a person can act on."""
    text = " ".join(str(text).split())
    if not text:
        raise ValueError(f"{LABELS[fact]} is empty.")
    if fact in DATES:
        for pattern in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(text, pattern).date().isoformat()
            except ValueError:
                pass
        raise ValueError(f"{LABELS[fact]} needs a date such as March 1, 2027.")
    if fact in MONEY:
        digits = re.sub(r"[$,\s]", "", text)
        if not digits.isdecimal():
            raise ValueError(f"{LABELS[fact]} needs a whole dollar amount such as $6,100,000.")
        return str(int(digits))
    if fact == "year_built":
        if not re.fullmatch(r"1[6-9]\d\d|20\d\d", text):
            raise ValueError("Year built needs a four-digit year such as 1996.")
        return text
    if fact == "sprinklers":
        if text.lower() not in ("yes", "no"):
            raise ValueError("Sprinklers needs yes or no.")
        return text.lower()
    if fact == "no_claims":
        # Any other words here could describe claims, and would be counted as having none.
        if text.lower() != "none":
            raise ValueError("Enter each claim's date, cause and amount, or tick that there were none.")
        return "none"
    if fact == "place":
        if not re.fullmatch(r".+, [A-Z]{2}", text):
            raise ValueError("City and state needs a form such as Toledo, OH.")
    return text


def show(fact: str, value: str | None) -> str:
    if value is None:
        return "Not found"
    if fact in MONEY:
        return f"${int(value):,}"
    if fact in DATES:
        day = date.fromisoformat(value)
        return f"{day:%B} {day.day}, {day.year}"
    return value.capitalize() if fact == "sprinklers" else value


# ---- 1. Verify ----

def _flat(text: str) -> str:
    return " ".join(text.split()).casefold()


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


# ---- 2. Facts as a whole, and gaps ----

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
        """Amounts paid on claims in the five years before the submission, or None if unknown."""
        received = self.get("received_date")
        if not self.claims:
            return [] if self.get("no_claims") else None
        paid = []
        for n in self.claims:
            when, amount = self.get(f"claim_date#{n}"), self.number(f"claim_paid#{n}")
            if when is None or amount is None or received is None:
                return None
            start = date.fromisoformat(received)
            start = start.replace(year=start.year - 5, day=min(start.day, 28))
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


# ---- 3. Rules ----

BUSINESS_TYPES = ["commercial printing", "cold storage", "warehousing", "hotels", "food processing",
                  "food distribution", "machine shops", "furniture manufacturing"]
STATES = ["IL", "IN", "KY", "MI", "NY", "OH", "PA", "WI"]
TITLES = {1: "Business type", 2: "State", 3: "Total insured value", 4: "Underwriter's authority",
          5: "Sprinklers", 6: "Year built", 7: "Claims", 8: "Start date"}
IF_NOT_MET = {1: "decline", 2: "decline", 3: "decline", 4: "refer", 5: "decline", 6: "refer", 7: "refer", 8: "refer"}


def apply_rules(facts: Facts) -> list[dict]:
    results = []

    def add(rule: int, met: bool | None, detail: str, keys: list[str]):
        result = "unclear" if met is None else "met" if met else "not met"
        results.append({"rule": rule, "title": TITLES[rule], "result": result, "detail": detail,
                        "facts": keys, "if_not_met": IF_NOT_MET[rule]})

    each = lambda name: [f"{name}#{n}" for n in facts.locations]
    values = lambda name: [facts.get(key) for key in each(name)]

    # Code only recognises the guide's own wording. Any other wording is left for the review agent.
    business = facts.get("business_type")
    known = business and business.casefold().rstrip("s") in [b.rstrip("s") for b in BUSINESS_TYPES]
    add(1, True if known else None, business or "Not found", ["business_type"])

    states = [p[-2:] if p else None for p in values("place")]
    outside = [s for s in states if s and s not in STATES]
    add(2, False if outside else None if None in states or not states else True,
        ", ".join(sorted({s for s in states if s})) or "Not found", each("place"))

    total = facts.total()
    text = f"${total:,}" if total is not None else "No agreed total"
    add(3, None if total is None else total >= 2_000_000, text, ["stated_total"])
    add(4, None if total is None else total <= UNDERWRITER_LIMIT, f"{text} against a limit of ${UNDERWRITER_LIMIT:,}", ["stated_total"])

    furniture = bool(business) and "furniture" in business.casefold()
    without, unknown = [], not facts.locations or business is None
    for n in facts.locations:
        value, has = facts.number(f"insured_value#{n}"), facts.get(f"sprinklers#{n}")
        needed = furniture or (value is not None and value > 10_000_000)
        if needed and has == "no":
            without.append(facts.get(f"place#{n}") or f"location {n}")
        elif has is None and (needed or value is None) or has == "no" and value is None:
            unknown = True
    add(5, False if without else None if unknown else True,
        f"None at {', '.join(without)}" if without else "Not known for every location" if unknown else "In place wherever the guide requires them",
        ["business_type", *each("insured_value"), *each("sprinklers")])

    years = values("year_built")
    old = [y for y in years if y and int(y) < 1970]
    add(6, False if old else None if None in years or not years else True,
        f"Oldest is {min(y for y in years if y)}" if any(years) else "Not found", each("year_built"))

    paid = facts.recent_claims()
    add(7, None if paid is None else len(paid) <= 3 and sum(paid) <= 250_000,
        "Not found" if paid is None else f"{len(paid)} in five years, ${sum(paid):,} paid",
        [f"claim_paid#{n}" for n in facts.claims] or ["no_claims"])

    days = facts.days_to_start()
    add(8, None if days is None else 5 <= days <= 90,
        "Not found" if days is None else f"{days} days after the submission was received", ["received_date", "start_date"])
    return results


# ---- 4. Suggestion ----

def suggest(rules: list[dict], gaps: list[dict]) -> str:
    """The guide's list, in order. The first line that applies wins."""
    if gaps:
        return "ask_broker"
    if any(r["result"] == "not met" and r["if_not_met"] == "decline" for r in rules):
        return "decline"
    if any(r["result"] != "met" for r in rules):
        return "refer"
    return "quote"


def combine(rules: list[dict], review: dict) -> dict:
    """Puts the review agent's opinion beside the code's results.

    Code's answer stands wherever code has one. If the agent's suggestion doesn't follow from
    the results, the app doesn't pass it on. It suggests referring and shows the disagreement.
    """
    opinions = {o["rule"]: o for o in review["rules"]}
    final, differences = [], []
    for rule in rules:
        opinion = opinions.get(rule["rule"])
        result = rule["result"]
        if opinion is None:
            differences.append(f"The review agent gave no answer on rule {rule['rule']}.")
        elif rule["rule"] == 1 and result == "unclear":
            result = opinion["result"]
        elif opinion["result"] != result:
            differences.append(f"Rule {rule['rule']}: the check says {result}, the review agent says {opinion['result']}.")
        final.append({**rule, "result": result, "reason": opinion["reason"] if opinion else ""})
    expected = suggest(final, [])
    if review["suggestion"] != expected:
        differences.append(f"The review agent suggested {review['suggestion']}, but the rule results lead to {expected}.")
    agreed = review["suggestion"] == expected
    return {"rules": final, "suggestion": expected if agreed else "refer", "agent_suggestion": review["suggestion"],
            "reasons": review["reasons"], "look_at": review["look_at"], "differences": differences}


# ---- The email to the broker ----

def broker_email(facts: Facts, gaps: list[dict]) -> str:
    """A draft that names exactly the open items. Written by code so that none is left out."""
    lines = []
    for gap in gaps:
        if gap["kind"] == "missing":
            lines.append(f"- {gap['label']}: this isn't in the files we received.")
        else:
            seen = "; ".join(f"{v['value']} ({v['source']})" for v in gap["values"])
            lines.append(f"- {gap['label']}: the files show different figures. {seen}. Which is right?")
    name = facts.get("insured_name") or "recent"
    return (f"Subject: {name}: details needed\n\nHello,\n\nThank you for the {name} submission. "
            f"Before an underwriter can review it, please confirm:\n\n" + "\n".join(lines) +
            "\n\nThank you,\nTarnfield Commercial Insurance")
