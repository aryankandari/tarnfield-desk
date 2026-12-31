"""The checks, without a database or a model."""
import pytest

from app import domain
from app.domain import Fact, ReadFact
from app.storage import files
from tests import fake_agents


def read(case_id):
    documents = files.broker_files(case_id)
    reading, _ = fake_agents.read_submission(documents)
    return documents, reading


def one(**changes):
    fact = dict(fact="insured_value", item=2, value="6100000", file="locations.xlsx", where="Locations!B3", quote="6100000")
    return ReadFact(**{**fact, **changes})


DOCUMENTS = files.broker_files("01-delmar-print-works")


def test_invented_quote_is_set_aside():
    kept, rejected = domain.verify([one(fact="year_built", value="1996", quote="1996")], DOCUMENTS)
    assert not kept and "not in the file" in rejected[0]["why"]


def test_real_quote_with_the_wrong_value_is_set_aside():
    kept, rejected = domain.verify([one(value="9100000")], DOCUMENTS)
    assert not kept and "don't show this value" in rejected[0]["why"]


def test_value_from_another_locations_row_is_set_aside():
    place = one(fact="place", value="Toledo, OH", where="Locations!A3", quote="Toledo, OH")
    kept, rejected = domain.verify([place, one(value="7200000", where="Locations!B2", quote="7200000")], DOCUMENTS)
    assert [f.fact for f in kept] == ["place"] and "another location" in rejected[0]["why"]


def test_wrong_label_is_corrected_when_the_quote_is_elsewhere():
    kept, _ = domain.verify([one(where="Locations!Z9")], DOCUMENTS)
    assert kept[0].where == "Locations!B3"


def test_a_short_quote_in_the_wrong_place_is_not_guessed():
    yes = dict(fact="sprinklers", value="yes", quote="Yes")
    kept, _ = domain.verify([one(**yes, where="[Locations!D3]")], DOCUMENTS)
    assert kept[0].where == "Locations!D3"
    kept, rejected = domain.verify([one(**yes, where="row 3")], DOCUMENTS)
    assert not kept and rejected


def test_facts_about_the_whole_submission_need_no_number():
    name = one(fact="insured_name", item=2, value="Delmar Print Works", file="application.pdf", where="page 1", quote="Delmar Print Works")
    kept, _ = domain.verify([name], DOCUMENTS)
    assert kept[0].key == "insured_name"


def test_date_must_match_the_whole_day():
    assert not domain.quote_supports("start_date", "2027-03-01", "March 15, 2027")
    assert domain.quote_supports("start_date", "2027-03-01", "from March 1, 2027.")


def test_files_that_disagree_give_no_value():
    dates = [Fact(fact="start_date", value=v, file=f, where="page 1", quote="x") for v, f in
             (("2027-03-01", "application.pdf"), ("2027-04-01", "covering-note.pdf"))]
    facts = domain.Facts(dates)
    assert facts.get("start_date") is None
    assert any(g["kind"] == "conflict" and g["key"] == "start_date" for g in domain.find_gaps(facts, []))


def test_a_persons_entry_replaces_the_readers():
    facts = domain.Facts([Fact(fact="year_built", item=1, value="1950", file="locations.xlsx"),
                          Fact(fact="year_built", item=1, value="1988", file="broker-reply.pdf", by="Asha Menon")])
    assert facts.get("year_built#1") == "1988"


def test_a_claim_older_than_five_years_is_not_counted():
    facts = domain.Facts([Fact(fact="received_date", value="2026-12-28", file="n"),
                          Fact(fact="claim_date", item=1, value="2021-06-01", file="n"),
                          Fact(fact="claim_paid", item=1, value="900000", file="n")])
    assert facts.recent_claims() == []


@pytest.mark.parametrize("total, limit, size, refer_to", [
    (1_999_999, "met", "not met", "Grace Holloway"), (10_000_000, "met", "met", "Grace Holloway"), (10_000_001, "not met", "met", "Grace Holloway"),
    (50_000_000, "not met", "met", "Grace Holloway"), (50_000_001, "not met", "met", "Helen Marsh")])
def test_limits_at_their_edges(total, limit, size, refer_to):
    facts = domain.Facts([Fact(fact="stated_total", value=str(total), file="application.pdf"),
                          Fact(fact="insured_value", item=1, value=str(total), file="locations.xlsx")])
    results = {r["rule"]: r["result"] for r in domain.apply_rules(facts)}
    assert (results[4], results[3]) == (limit, size)
    assert domain.higher_authority(facts)[0] == refer_to


def test_unusual_business_wording_is_left_to_the_review_agent():
    facts = domain.Facts([Fact(fact="business_type", value="Precision metal turning", file="application.pdf")])
    assert domain.apply_rules(facts)[0]["result"] == "unclear"


def test_review_that_does_not_follow_the_rules_becomes_a_referral():
    _, reading = read("06-kessler-machine-shop")
    facts = domain.Facts(domain.verify(reading.facts, files.broker_files("06-kessler-machine-shop"))[0])
    opinion, _ = fake_agents.review_submission(facts)
    combined = domain.combine(domain.apply_rules(facts), {**opinion.model_dump(), "suggestion": "quote"})
    assert combined["suggestion"] == "refer" and combined["agent_suggestion"] == "quote" and combined["differences"]


def test_agents_cannot_reach_the_answer_key():
    assert files.path_for("01-delmar-print-works", "../../evals/answer-key.json") is None
    with pytest.raises(ValueError):
        files.broker_files("../evals")
    names = {d.name for case in files.case_ids() for d in files.broker_files(case)}
    assert names == {"application.pdf", "covering-note.pdf", "claims-history.pdf", "locations.xlsx"}
