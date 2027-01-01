"""Feedback from people, and the page that adds it up."""
import itertools

from app.domain import summarise
from app.storage import db
from app.workflow import flow

CALL = {"model": "m", "prompt_version": "p1"}
ids = itertools.count(1)


def line(action, submission="a", actor="Paul", **parts):
    empty = dict.fromkeys(("call", "decision", "changes", "feedback", "facts", "gaps"))
    return {**empty, "id": next(ids), "submission_id": submission, "actor": actor, "action": action, **parts}


def fact(name, item=0):
    return {"fact": name, "item": item}


def read(**parts):
    return line("Read the files", call=CALL, facts=[fact("start_date"), fact("stated_total"), fact("place", 1)], gaps=[{"key": "stated_total"}], **parts)


def counts(lines, which="reviewers"):
    return next(iter(summarise(lines)[which].values()))


def test_only_real_corrections_count_against_the_reader():
    lines = [read(), line("Added or corrected facts", changes=[fact("stated_total"), fact("year_built", 1)]),
             line("Added or corrected facts", changes=[fact("start_date")]), line("Added or corrected facts", changes=[fact("start_date")])]
    assert counts(lines, "readers") == {"files_read": 1, "facts_read": 3, "corrected": 1}


def test_only_the_first_decision_answers_a_suggestion():
    lines = [line("Suggested: refer", call=CALL), line("Decided: refer", decision={"differs": False}), line("Decided: quote", decision={"differs": True}),
             line("Suggested: quote", "b", call=CALL), line("Sent back to the assistant", "b"), line("Suggested: quote", "b", call=CALL),
             line("Decided: decline", "b", decision={"differs": True})]
    assert counts(lines) == {"suggestions": 3, "decided": 2, "matched": 1, "sent_back": 1, "up": 0, "down": 0}


def test_a_changed_mind_counts_once_and_versions_are_kept_apart():
    up, down = {"helpful": True}, {"helpful": False, "problem": "fact", "note": ""}
    lines = [line("Suggested: quote", call=CALL), line("x", feedback=down), line("x", feedback=up), line("x", actor="Lena", feedback=down),
             line("Suggested: quote", "b", call={**CALL, "prompt_version": "p2"}), line("x", "b", feedback=down)]
    found = summarise(lines)
    assert [(c["up"], c["down"]) for c in found["reviewers"].values()] == [(1, 1), (0, 1)] and len(found["down"]) == 2


def test_feedback_from_button_to_page(desk):
    s = desk.ready("02-orrin-cold-storage")
    assert "Only an underwriter" in desk.do(s, "feedback", helpful="yes")
    desk.be("paul")
    assert "Say what was wrong" in desk.do(s, "feedback", helpful="no")
    desk.do(s, "feedback", helpful="no", problem="reasons", note="<b>Too short</b>")
    page = desk.client.get("/quality").text
    assert "The reasons didn&#39;t help" in page and "&lt;b&gt;Too short" in page and "<b>Too short" not in page
    desk.do(s, "feedback", helpful="yes")
    assert "Too short" not in desk.client.get("/quality").text
    assert [l["action"] for l in db.record_of(s)][-2:] == ["Found the suggestion not helpful", "Found the suggestion helpful"]
    desk.do(s, "decide", choice="quote", reason="Feedback doesn't get in the way.")
    assert desk.status(s) == "decided" and flow.state_of(s)["decision"]["choice"] == "quote"


def test_settling_files_that_disagree_is_not_a_correction(desk):
    s = desk.fresh("05-ridgeway-foods")
    desk.do(s, "facts", source="Phone call with Imogen", **{"value:stated_total": "$16,400,000"})
    lines = [found for found in db.lines_for_quality() if found["submission_id"] == s]
    assert counts(lines, "readers")["corrected"] == 0
    desk.do(s, "facts", source="Phone call with Imogen", key="start_date", new_value="March 2, 2027")
    lines = [found for found in db.lines_for_quality() if found["submission_id"] == s]
    assert counts(lines, "readers")["corrected"] == 1


def test_feedback_needs_a_suggestion_and_the_page_needs_sign_in(desk):
    s = desk.fresh("02-orrin-cold-storage")
    desk.be("paul")
    assert "no suggestion" in desk.do(s, "feedback", helpful="yes")
    desk.client.cookies.clear()
    assert "Passcode" in desk.client.get("/quality").text
