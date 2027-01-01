"""Personal details must not reach the model or LangSmith. Every detail here is made up."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import langsmith
import openai
import pytest

from app import agents
from app.agents import client as model
from app.agents.reader import read_submission
from app.agents.reviewer import review_submission
from app.agents.tracing import only_what_the_model_saw
from app.domain import Document, Fact, Facts, Hider, leftovers, verify
from app.storage import db, files
from app.workflow import flow

REAL_CLIENT = openai.OpenAI
SECRETS = ["Marcy", "Doyle", "marcy.doyle@halden.example", "(614) 555-0142", "Victor", "Hale", "(937) 555-0117"]


def hide(text):
    return Hider([text]).hide(text)


@pytest.mark.parametrize("text, secret", [
    ("Email pat.o'neil@broker.example today", "neil@broker.example"), ("Call 614-555-0142 now", "555-0142"), ("Call (614) 555-0142", "555-0142"),
    ("Call 555-0142", "555-0142"), ("Mobile +44 20 7946 0958", "7946"), ("Cell 6145550142", "6145550142"), ("SSN 123-45-6789", "6789"),
    ("Social security number: 123456789", "123456789"), ("EIN 12-3456789", "3456789"), ("Account number: 000123456", "000123456"),
    ("Card 4111 1111 1111 1111", "1111"), ("Date of birth: March 4, 1971", "1971"), ("DOB 03/04/1971", "1971"),
    ("Lives at 42 Elm Grove Road, Toledo", "Elm Grove"), ("Regards,\nMarcy Doyle\nHalden", "Doyle"), ("Claimant: Victor Hale fell", "Hale"),
    ("We spoke to Ms. Reed about it", "Reed"), ("Contact: Jo Park. Later Jo rang back.", "Jo")])
def test_each_kind_is_hidden_and_put_back(text, secret):
    hider = Hider([text])
    hidden = hider.hide(text)
    assert secret not in hidden and "[" in hidden
    assert hider.restore(hidden) == text


HARD = [
    ("Regards,\nPriya Raman, Account Executive\nHalden", "Raman"), ("Thanks - Priya Raman", "Raman"), ("Cheers,\nPriya Raman", "Raman"), ("REGARDS,\nPRIYA RAMAN", "RAMAN"),
    ("Our client's manager Priya Raman will meet your surveyor.", "Raman"), ("Slip and fall, John Keller, broken wrist", "Keller"), ("Employee John Keller injured his back", "Keller"),
    ("The owner, Maria Lopez, has run it since 1990.", "Lopez"), ("From: Priya Raman <priya@x.example>", "Raman"), ("Dear Dana Whitfield,", "Whitfield"), ("Name: John Keller", "Keller"),
    ("Owner: Maria Lopez", "Lopez"), ("contact: priya raman", "raman"), ("Claimant: J. Keller", "Keller"), ("Claimant: Jos\u00e9 N\u00fa\u00f1ez", "N\u00fa\u00f1ez"), ("Claimant: Anna van der Berg", "Berg"),
    ("Claimant: Mary-Ann O'Neil", "Neil"), ("priya at halden dot example", "priya"), ("614.555.0142", "0142"), ("(614)\n555-0142", "0142"), ("Tel 555 0142", "0142"), ("SSN 123 45 6789", "6789"),
    ("PO Box 4471, Toledo", "4471"), ("42 elm grove road", "elm"), ("Toledo, OH 43604", "43604"), ("Claimant has diabetes and a prior back injury", "diabetes"),
    ("Claimant has diabetes and a prior back injury", "back injury"), ("Van reg HJK 4821 hit a wall", "4821"), ("DOB 04-03-1971", "1971"), ("Claimant aged 54", "54"), ("A 54-year-old guest fell", "54"),
    ("See linkedin.com/in/priya-raman", "priya-raman"), ("February 11, 2024 Slip by Tom Hanley $42,500", "Hanley"), ("Injury to warehouse worker Aisha Khan", "Khan"), ("Please copy Wei Zhang on replies.", "Zhang"),
    ("Spoke with Siobhan Byrne yesterday", "Byrne"), ("Settled with Mr Okafor in May.", "Okafor")]


@pytest.mark.parametrize("text, secret", HARD)
def test_hard_cases_are_hidden_and_put_back(text, secret):
    hider = Hider([text])
    hidden = hider.hide(text)
    assert secret not in hidden and hider.restore(hidden) == text


@pytest.mark.parametrize("text", [
    "Total insured value $5,200,000", "5200000", "38000000", "125000000", "March 1, 2027", "2027-03-01", "Dayton, OH", "1988", "Commercial printing",
    "February 11, 2024 Water damage $42,500", "Halden Brokerage", "Property and general liability", "Claimant slipped on ice"])
def test_ordinary_facts_are_left_alone(text):
    assert hide(text) == text and leftovers(text) == []


def test_a_name_found_in_one_file_is_hidden_in_all():
    texts = ["Regards,\nMarcy Doyle", "Ask Marcy, or Doyle at the office"]
    assert "Marcy" not in Hider(texts).hide(texts[1]) and "Doyle" not in Hider(texts).hide(texts[1])


def test_the_last_check_blocks_the_call(desk, monkeypatch):
    monkeypatch.setattr(model, "MODEL_KEY", "test")
    monkeypatch.setattr(openai, "OpenAI", lambda **_: pytest.fail("The model must not be called"))
    for text in ("write to jo@localhost", "ring 555-0142", "123-45-6789"):
        with pytest.raises(agents.AgentProblem, match="nothing was sent"):
            model.ask("Reader agent", "reader", text, None)


@pytest.fixture
def sent(monkeypatch):
    """The exact requests that would go to the model."""
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append(request.content.decode())
        text = body["messages"][1]["content"]
        if "<guide>" in text:
            answer = {"rules": [], "suggestion": "refer", "reasons": ["See the note about [PERSON_1]."], "look_at": []}
        else:
            marcy = re.search(r"\[PERSON_\d+\](?=\nHalden)", text)[0]
            answer = {"flagged_text": [], "facts": [
                {"fact": "broker", "item": 0, "value": "Halden Brokerage", "file": "covering-note.pdf", "where": "page 1", "quote": f"{marcy}\nHalden Brokerage"},
                {"fact": "claim_cause", "item": 1, "value": "Water damage", "file": "claims-history.pdf", "where": "page 1", "quote": "February 11, 2024 Water damage $42,500"}]}
        return httpx.Response(200, json={"id": "x", "object": "chat.completion", "created": 0, "model": "m", "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                                         "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps(answer)}}]})

    monkeypatch.setattr(model, "MODEL_KEY", "test")
    monkeypatch.setattr(openai, "OpenAI", lambda **o: REAL_CLIENT(**o, http_client=httpx.Client(transport=httpx.MockTransport(handler))))
    return requests


def test_delmars_details_never_reach_the_model(desk, sent):
    documents = files.broker_files("01-delmar-print-works")
    originals = " ".join(text for d in documents for text in d.pieces.values())
    assert all(secret in originals for secret in SECRETS)

    reading, call = read_submission(documents)
    assert not [secret for secret in SECRETS if secret in sent[0]]
    assert "Delmar Print Works" in sent[0] and "18,400,000" in sent[0]
    assert call.hidden["email"] == 1 and call.hidden["phone number"] == 2
    kept, rejected = verify(reading.facts, documents)   # against the real files
    assert len(kept) == 2 and not rejected and "Marcy Doyle" in kept[0].quote


def test_the_review_agent_gets_no_names(desk, sent):
    facts = Facts([Fact(fact=f, item=i, value=v, file="x") for f, i, v in (
        ("insured_name", 0, "Delmar Print Works"), ("broker", 0, "Halden Brokerage"), ("business_type", 0, "Commercial printing"),
        ("received_date", 0, "2026-12-28"), ("start_date", 0, "2027-03-01"), ("stated_total", 0, "7200000"), ("insured_value", 1, "7200000"),
        ("claim_date", 1, "2024-02-11"), ("claim_paid", 1, "42500"), ("claim_cause", 1, "Fall, claimant: Victor Hale, 937-555-0117"))])
    review, call = review_submission(facts)
    assert not [w for w in ("Delmar", "Halden", "Victor", "Hale", "555-0117") if w in sent[0]]
    assert sent[0].count("confirmed, but not shown to you") == 2
    assert "Commercial printing" in sent[0] and review.reasons == ["See the note about Victor Hale."] and call.hidden == {"phone number": 1, "name": 1}


@pytest.fixture
def pretend_langsmith():
    """A small web server that keeps everything LangSmith would be sent."""
    posted = []

    class Keep(BaseHTTPRequestHandler):
        def do_POST(self):
            posted.append(self.rfile.read(int(self.headers["content-length"])).decode())
            self.send_response(202)
            self.send_header("content-length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

        do_PATCH = do_POST

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Keep)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield langsmith.Client(api_url=f"http://127.0.0.1:{server.server_port}", api_key="test", auto_batch_tracing=False,
                           anonymizer=only_what_the_model_saw), posted
    server.shutdown()


def test_langsmith_gets_only_what_the_model_saw(desk, sent, pretend_langsmith, monkeypatch):
    client, posted = pretend_langsmith
    monkeypatch.setattr(agents, "read_submission", read_submission)
    with langsmith.tracing_context(enabled=True, client=client):
        s = db.add_submission("01-delmar-print-works")
        flow.start(s)
        desk.do(s, "facts", source="Call with Marcy Doyle", quote="(614) 555-0142", **{"value:year_built#1": "1988"})
    everything = "".join(posted)
    assert "Reader agent" in everything and "[PERSON_1]" in everything and "Water damage" in everything
    assert not [secret for secret in SECRETS if secret in everything]
    line = db.record_of(s)[0]["data"]
    assert "Marcy Doyle" in json.dumps(line["facts"]) and line["call"]["hidden"]["email"] == 1   # the record keeps the real words


def test_errors_sent_to_langsmith_carry_no_message():
    assert only_what_the_model_saw({"error": "ValueError('Marcy Doyle')\nTraceback"}) == {"error": "ValueError"}


def test_a_reading_that_stops_early_is_asked_for_again(monkeypatch):
    from app.domain import CallInfo, Reading
    from tests import fake_agents
    documents = files.broker_files("02-orrin-cold-storage")
    full, _ = fake_agents.read_submission(documents)
    answers = [Reading(facts=full.facts[:1], flagged_text=[]), full]
    monkeypatch.setattr(model, "ask", lambda *_: (answers.pop(0), CallInfo(agent="Reader agent", model="m", prompt_version="v")))
    assert len(read_submission(documents)[0].facts) == len(full.facts) and not answers
