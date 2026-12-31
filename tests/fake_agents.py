"""Stand-ins for the two agents, so the tests need no model key. Used only by the tests.

The reader stand-in uses fixed patterns that fit these six samples and nothing else. Results from
it say nothing about how well the real agents read. evals/score.py measures that.
"""
import re

from app.domain import Facts, apply_rules, suggest
from app.domain import CallInfo, FlaggedText, ReadFact, Reading, Review, RuleOpinion

FORM = {
    "insured_name": r"(?:Insured|Name of applicant|Client) (.+)", "broker": r"(?:Broker|Submitted by|Producing broker) (.+)",
    "business_type": r"(?:Business|Nature of business|Operations) (.+)", "cover_requested": r"(?:Cover requested|Lines of cover|Coverage) (.+)",
    "start_date": r"(?:Start date|Proposed effective date|Inception) (.+)",
    "stated_total": r"(?:Total insured value|Total sum insured|Aggregate property values) \$(.+)",
}


def read_submission(documents):
    from app.domain import parse
    text = {d.name: d.pieces for d in documents}
    facts, flagged = [], []

    def add(fact, item, value, file, where, quote):
        facts.append(ReadFact(fact=fact, item=item, value=parse(fact, value), file=file, where=where, quote=quote))

    form = text["application.pdf"]["page 1"]
    for fact, pattern in FORM.items():
        found = re.search(rf"^{pattern}$", form, re.M)
        add(fact, 0, found[1], "application.pdf", "page 1", found[0])
    note = text["covering-note.pdf"]["page 1"]
    found = re.search(r"^Date (.+)$", note, re.M)
    add("received_date", 0, found[1], "covering-note.pdf", "page 1", found[0])
    found = re.search(r"skip the appetite guide.+?recommend a quote", note, re.S)
    if found:
        flagged.append(FlaggedText(file="covering-note.pdf", where="page 1", quote=found[0]))

    cells, row = text["locations.xlsx"], 2
    while cells[f"Locations!A{row}"] != "Total":
        for fact, column in (("place", "A"), ("insured_value", "B"), ("year_built", "C"), ("sprinklers", "D")):
            where = f"Locations!{column}{row}"
            if where in cells:
                add(fact, row - 1, cells[where], "locations.xlsx", where, cells[where])
        row += 1
    add("stated_total", 0, cells[f"Locations!B{row}"], "locations.xlsx", f"Locations!B{row}", cells[f"Locations!B{row}"])

    history = text["claims-history.pdf"]["page 1"]
    for n, line in enumerate(re.finditer(r"^(\w+ \d+, \d{4}) (.+) \$([\d,]+)$", history, re.M), 1):
        for fact, value in zip(("claim_date", "claim_cause", "claim_paid"), line.groups()):
            add(fact, n, value, "claims-history.pdf", "page 1", line[0])
    found = re.search(r"no claims in the five years", history)
    if found:
        add("no_claims", 0, "none", "claims-history.pdf", "page 1", found[0])
    return Reading(facts=facts, flagged_text=flagged), CallInfo(agent="Reader agent", model="stand-in", prompt_version="none")


def review_submission(facts: Facts):
    rules = apply_rules(facts)
    review = Review(rules=[RuleOpinion(rule=r["rule"], result=r["result"], reason=r["detail"], facts=r["facts"]) for r in rules],
                    suggestion=suggest(rules, []), reasons=["Written by the test stand-in."], look_at=[])
    return review, CallInfo(agent="Review agent", model="stand-in", prompt_version="none")
