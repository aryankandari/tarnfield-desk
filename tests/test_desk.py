"""The app from end to end, over HTTP, with stand-in agents and a real database."""
import json
from datetime import datetime, timedelta, timezone

import httpx
import openai
import psycopg
import pytest

from app import agents
from app.agents import client as model
from app.domain import Reading
from app.settings import ROOT
from app.storage import db
from app.web.common import nice_time
from app.workflow import flow
from tests import fake_agents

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
    assert "above an underwriter" in desk.do(s, "decide", choice="quote", reason="Meets the other rules.")
    desk.do(s, "decide", choice="refer", reason="Over my limit.", refer_to="Grace Holloway")
    desk.be("grace")
    page = desk.do(s, "decide", choice="quote", reason="Meets every other rule.")
    assert "Meets every other rule." in page and desk.status(s) == "decided"
    assert "Decides the referral from Paul Renner" in page and "Differs from" not in page

    lines = db.record_of(s)
    assert [l["action"] for l in lines] == ["Read the files", "Asked the broker", "Added or corrected facts",
                                            "Confirmed the facts", "Suggested: refer", "Decided: refer", "Decided: quote"]
    assert "broker-reply.pdf" in [f["name"] for f in lines[2]["data"]["files"]]
    assert all(len(f["sha256"]) == 64 for f in lines[0]["data"]["files"])


@pytest.fixture
def no_history(desk, monkeypatch):
    """Orrin, as if the broker had sent no claims history."""
    def without_claims(documents):
        reading, call = fake_agents.read_submission(documents)
        reading.facts = [f for f in reading.facts if not f.fact.startswith("claim_")]
        return reading, call

    monkeypatch.setattr(agents, "read_submission", without_claims)
    return desk.fresh("02-orrin-cold-storage")


CLAIMS = {"value:claim_date#1": "June 3, 2023", "value:claim_cause#1": "Wind damage to roof", "value:claim_paid#1": "$18,200",
          "value:claim_date#2": "May 1, 2025", "value:claim_cause#2": "Water damage", "value:claim_paid#2": "$240,000"}


def test_missing_claims_history_from_reply_to_decision(desk, no_history):
    s = no_history
    assert [g["key"] for g in flow.state_of(s)["gaps"]] == ["no_claims"]
    page = desk.client.get(f"/submissions/{s}").text
    assert "Claims history: this isn&#39;t in the files" in page
    assert all(f'name="{name}"' in page for name in [*CLAIMS, "value:no_claims"])
    desk.do(s, "ask", email="Please send the claims history.")
    desk.do(s, "facts", source="Email from Marcy", **CLAIMS)
    state = flow.state_of(s)
    assert state["gaps"] == [] and state["rules"][6]["result"] == "not met"  # $258,200 is over $250,000
    desk.do(s, "confirm")
    assert flow.state_of(s)["review"]["suggestion"] == "refer"
    desk.be("paul")
    desk.do(s, "decide", choice="refer", reason="The claims are heavy.", refer_to="Sam Idris")
    assert desk.status(s) == "referred"


def test_broker_confirms_no_claims_then_one_turns_up(desk, no_history):
    s = no_history
    desk.do(s, "facts", source="Phone call with Marcy", **{"value:no_claims": "none"})
    assert flow.state_of(s)["gaps"] == [] and flow.state_of(s)["rules"][6]["result"] == "met"
    assert "Add a claim" in desk.client.get(f"/submissions/{s}").text
    desk.do(s, "facts", source="Email from Marcy", **{**CLAIMS, "value:claim_paid#2": "$300,000"})
    assert flow.state_of(s)["rules"][6]["result"] == "not met"


def test_unclear_claims_answers_are_not_accepted(desk, no_history):
    s = no_history
    assert "not both" in desk.do(s, "facts", source="Email", **{**CLAIMS, "value:no_claims": "none"})
    assert "date, cause and amount" in desk.do(s, "facts", source="Email", **{"value:no_claims": "3 claims, $90,000"})
    assert [g["key"] for g in flow.state_of(s)["gaps"]] == ["no_claims"]
    desk.do(s, "facts", source="Email", **{"value:claim_date#1": "June 3, 2023"})  # half a claim leaves the rest open
    assert [g["key"] for g in flow.state_of(s)["gaps"]] == ["claim_cause#1", "claim_paid#1"]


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
    assert "You can&#39;t quote this" in desk.do(s, "decide", choice="quote", reason="Looks fine")
    assert "Choose who to refer" in desk.do(s, "decide", choice="refer", reason="Over my limit", refer_to="Paul Renner")
    assert desk.status(s) == "ready to decide"

    desk.do(s, "decide", choice="refer", reason="Over my limit", refer_to="Grace Holloway")
    assert desk.status(s) == "referred"
    assert "Grace Holloway, who decides" in desk.do(s, "decide", choice="quote", reason="Trying again")
    desk.be("sam")
    assert "Grace Holloway, who decides" in desk.do(s, "decide", choice="quote", reason="Not mine")
    desk.be("grace")
    desk.do(s, "decide", choice="quote", reason="Good protection at every site.")
    assert desk.status(s) == "decided"


def test_an_exception_to_the_guide_is_referred_whatever_its_size(desk):
    s = desk.ready("03-tolland-furniture")  # $9,600,000, but no sprinklers at one plant
    desk.be("paul")
    assert "exception to the guide" in desk.do(s, "decide", choice="quote", reason="Sprinklers are planned.")
    assert desk.status(s) == "ready to decide"
    desk.do(s, "decide", choice="refer", reason="Sprinklers are planned.", refer_to="Grace Holloway")
    desk.be("grace")
    desk.do(s, "decide", choice="quote", reason="Allowed once they are fitted.")
    assert desk.status(s) == "decided"
    assert flow.state_of(s)["decision"]["differs"]  # the suggestion was to decline


def test_an_underwriter_may_decline_above_their_limit(desk):
    s = desk.ready("04-benning-hotels")
    desk.be("paul")
    desk.do(s, "decide", choice="decline", reason="Too many hotels already.")
    assert desk.status(s) == "decided"


def test_claims_rule_only_affects_the_suggestion(desk):
    s = desk.ready("06-kessler-machine-shop")
    desk.be("paul")
    desk.do(s, "decide", choice="quote", reason="The claims are unrelated.")
    assert desk.status(s) == "decided"
    assert flow.state_of(s)["decision"]["differs"]


@pytest.mark.parametrize("person", ["asha", "grace", "helen", "ruth"])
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
    monkeypatch.setattr(model, "MODEL_KEY", "test")
    monkeypatch.setattr(model, "MAX_MODEL_CALLS_PER_DAY", 0)
    with pytest.raises(agents.AgentProblem, match="limit"):
        model.ask("Reader agent", "reader", "", None)


REAL_CLIENT = openai.OpenAI


def model_that_answers(monkeypatch, handler):
    """The real client, with its web requests answered by handler."""
    monkeypatch.setattr(model, "MODEL_KEY", "test")
    monkeypatch.setattr(openai, "OpenAI", lambda **options: REAL_CLIENT(
        **{**options, "max_retries": 0}, http_client=httpx.Client(transport=httpx.MockTransport(handler))))


def reply(content):
    return httpx.Response(200, json={
        "id": "x", "object": "chat.completion", "created": 0, "model": "test-model",
        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10}})


def test_the_agents_request_and_answer(desk, monkeypatch):
    sent = {}

    def handler(request):
        sent.update(json.loads(request.content))
        return reply('{"facts": [], "flagged_text": []}')

    model_that_answers(monkeypatch, handler)
    answer, call = model.ask("Reader agent", "reader", "the files", Reading)
    assert answer == Reading(facts=[], flagged_text=[]) and (call.model, call.input_tokens) == ("test-model", 7)
    assert sent["response_format"]["json_schema"]["strict"] and "tools" not in sent
    assert [m["role"] for m in sent["messages"]] == ["system", "user"]


def test_paid_calls_that_fail_still_count(desk, monkeypatch):
    def too_slow(request):
        raise httpx.ReadTimeout("slow", request=request)

    # A badly formed answer is asked for twice, and both calls count.
    for handler, problem, calls in ((lambda _: reply('{"facts": ['), "cut off", 2), (too_slow, "too long", 1)):
        model_that_answers(monkeypatch, handler)
        before = db.model_calls_today()
        with pytest.raises(agents.AgentProblem, match=problem):
            model.ask("Reader agent", "reader", "", Reading)
        assert db.model_calls_today() == before + calls


def test_a_badly_formed_answer_is_asked_for_once_more(desk, monkeypatch):
    answers = iter(['{"facts": [', '{"facts": [], "flagged_text": []}'])
    model_that_answers(monkeypatch, lambda _: reply(next(answers)))
    assert model.ask("Reader agent", "reader", "the files", Reading)[0].facts == []


def test_a_missing_key_is_explained(desk, monkeypatch):
    monkeypatch.setattr(model, "MODEL_KEY", "")
    with pytest.raises(agents.AgentProblem, match="No model key"):
        model.ask("Reader agent", "reader", "", Reading)


def test_record_times_are_shown_in_utc():
    india = timezone(timedelta(hours=5, minutes=30))
    assert nice_time(datetime(2026, 12, 31, 2, 0, tzinfo=india)) == "Dec 30, 2026, 20:30 UTC"


def test_record_downloads(desk):
    s = desk.fresh("02-orrin-cold-storage")
    assert desk.client.get(f"/submissions/{s}/record.json").json()[0]["actor"] == "Reader agent"
