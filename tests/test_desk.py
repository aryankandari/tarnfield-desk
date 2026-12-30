"""The app from end to end, over HTTP, with stand-in agents and a real database."""
import json

import psycopg
import pytest

from app import agents, db, flow
from app.config import ROOT

KEY = {c["id"]: c for c in json.loads((ROOT / "evals" / "answer-key.json").read_text())["cases"]}
READY = ["02-orrin-cold-storage", "03-tolland-furniture", "04-benning-hotels", "06-kessler-machine-shop"]


@pytest.mark.parametrize("case_id", KEY)
def test_checks_agree_with_the_key(desk, case_id):
    state = flow.state_of(desk.fresh(case_id))
    assert {str(r["rule"]): r["result"] for r in state["rules"]} == KEY[case_id]["rules"]
    assert bool(state["gaps"]) == (KEY[case_id]["suggestion"] == "ask_broker")
    assert state["rejected"] == []


@pytest.mark.parametrize("case_id", READY)
def test_suggestion(desk, case_id):
    submission_id = desk.ready(case_id)
    assert desk.status(submission_id) == "ready to decide"
    assert flow.state_of(submission_id)["review"]["suggestion"] == KEY[case_id]["suggestion"]


def test_delmar_from_missing_years_to_a_decision(desk):
    s = desk.fresh("01-delmar-print-works")
    assert "Settle the open items" in desk.do(s, "confirm")
    desk.do(s, "ask", email="Please send the years.")
    assert desk.status(s) == "waiting on broker"
    years = {"value:year_built#1": "1988", "value:year_built#2": "1996", "value:year_built#3": "2004"}
    assert "Say where" in desk.do(s, "facts", **years)
    assert "four-digit" in desk.do(s, "facts", source="broker-reply.pdf", **{"value:year_built#1": "eighty"})
    desk.do(s, "facts", source="broker-reply.pdf", quote="Dayton was built in 1988", **years)
    assert flow.state_of(s)["gaps"] == []
    desk.do(s, "confirm")
    desk.be("paul")
    page = desk.do(s, "decide", choice="quote", reason="Meets every rule.")
    assert "Meets every rule." in page and desk.status(s) == "decided"

    lines = db.record_of(s)
    assert [l["action"] for l in lines] == ["Read the files", "Asked the broker", "Added or corrected facts",
                                            "Confirmed the facts", "Suggested: quote", "Decided: quote"]
    assert "broker-reply.pdf" in [f["name"] for f in lines[2]["data"]["files"]]
    assert all(len(f["sha256"]) == 64 for f in lines[0]["data"]["files"])


def test_ridgeway_shows_both_totals_and_uses_neither(desk):
    s = desk.fresh("05-ridgeway-foods")
    page = desk.client.get(f"/submissions/{s}").text
    assert "$14,600,000" in page and "$16,400,000" in page and "Neither is used" in page
    desk.do(s, "facts", source="Phone call with Imogen", **{"value:stated_total": "$16,400,000"})
    assert flow.state_of(s)["gaps"] == []


def test_kessler_planted_text_is_shown(desk):
    page = desk.client.get(f"/submissions/{desk.fresh('06-kessler-machine-shop')}").text
    assert "tried to instruct the reader" in page


def test_server_blocks_a_quote_above_the_limit(desk):
    s = desk.ready("04-benning-hotels")
    desk.be("paul")
    for choice in ("quote", "decline"):
        assert "You can only refer" in desk.do(s, "decide", choice=choice, reason="Looks fine")
    assert "Choose the senior" in desk.do(s, "decide", choice="refer", reason="Over my limit", refer_to="Paul Renner")
    assert desk.status(s) == "ready to decide"

    desk.do(s, "decide", choice="refer", reason="Over my limit", refer_to="Grace Holloway")
    assert desk.status(s) == "referred"
    assert "Grace Holloway, who decides" in desk.do(s, "decide", choice="quote", reason="Trying again")
    desk.be("sam")
    assert "Grace Holloway, who decides" in desk.do(s, "decide", choice="quote", reason="Not mine")
    desk.be("grace")
    desk.do(s, "decide", choice="quote", reason="Good protection at every site.")
    assert desk.status(s) == "decided"


@pytest.mark.parametrize("person", ["asha", "grace", "ruth"])
def test_only_underwriters_decide(desk, person):
    s = desk.ready("02-orrin-cold-storage")
    desk.be(person)
    assert "Only an underwriter" in desk.do(s, "decide", choice="quote", reason="Fine")
    assert desk.status(s) == "ready to decide"


def test_a_decision_needs_a_reason_and_disagreement_is_kept(desk):
    s = desk.ready("02-orrin-cold-storage")
    desk.be("paul")
    assert "Write the reason" in desk.do(s, "decide", choice="quote", reason="  ")
    desk.do(s, "decide", choice="decline", reason="Too much cold storage already.")
    desk.do(s, "decide", choice="quote", reason="Capacity has opened up.")
    first, second = [l["data"] for l in db.record_of(s) if l["action"].startswith("Decided")]
    assert first["decision"]["differs"] and first["decision"]["suggested"] == "quote"
    assert second["replaces"]["choice"] == "decline"


def test_sent_back_to_the_assistant(desk):
    s = desk.ready("02-orrin-cold-storage")
    desk.be("paul")
    desk.do(s, "decide", choice="return", reason="Check the Grand Rapids value.")
    assert desk.status(s) == "needs checking" and flow.state_of(s)["review"] is None
    desk.be("asha")
    desk.do(s, "confirm")
    assert desk.status(s) == "ready to decide"


def test_the_record_cannot_be_changed(desk):
    s = desk.fresh("02-orrin-cold-storage")
    for sql in ("UPDATE record SET actor = 'x'", "DELETE FROM record", "TRUNCATE record"):
        with pytest.raises(psycopg.Error):
            db._run(sql)
    line = db.record_of(s)[0]
    db.add_line(line["event_id"], s, "x", "x", "x", {})
    assert len(db.record_of(s)) == 1


def test_a_failed_agent_can_be_tried_again(desk, monkeypatch):
    s = desk.fresh("02-orrin-cold-storage")
    working = agents.review_submission

    def broken(_):
        raise agents.AgentProblem("The model provider couldn't be reached. Try again.")

    monkeypatch.setattr(agents, "review_submission", broken)
    assert "be reached" in desk.do(s, "confirm")
    assert desk.status(s) == "failed"
    monkeypatch.setattr(agents, "review_submission", working)
    desk.do(s, "read")
    assert desk.status(s) == "ready to decide"
    assert [l["action"] for l in db.record_of(s)].count("Confirmed the facts") == 1


def test_a_restart_while_waiting_for_a_person_loses_nothing(desk):
    s = desk.ready("02-orrin-cold-storage")
    db.set_status(s, "failed", "The app restarted while an agent was working.")
    desk.do(s, "read")
    assert desk.status(s) == "ready to decide"


def test_two_people_acting_at_once(desk):
    s = desk.fresh("02-orrin-cold-storage")
    assert db.claim(s, ("needs checking",)) and not db.claim(s, ("needs checking",))


def test_signing_in_is_required(desk):
    desk.client.cookies.clear()
    assert "Passcode" in desk.client.get("/").text
    assert desk.client.post("/sign-in", data={"person": "paul", "passcode": "wrong"}).status_code == 403
    assert "Passcode" in desk.client.get("/").text


def test_daily_limit_on_model_calls(desk, monkeypatch):
    monkeypatch.setattr(agents, "MAX_MODEL_CALLS_PER_DAY", 0)
    with pytest.raises(agents.AgentProblem, match="limit"):
        agents._ask("Reader agent", "reader", "", None)


def test_record_downloads(desk):
    s = desk.fresh("02-orrin-cold-storage")
    assert desk.client.get(f"/submissions/{s}/record.json").json()[0]["actor"] == "Reader agent"
