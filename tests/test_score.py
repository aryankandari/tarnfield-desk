"""The scorer has to notice mistakes, not only count successes."""
from app import agents
from app.storage import files
from evals import score
from tests import fake_agents


def run(monkeypatch, case_id, reader=fake_agents.read_submission):
    monkeypatch.setattr(agents, "read_submission", reader)
    monkeypatch.setattr(agents, "review_submission", fake_agents.review_submission)
    return score.one_run(case_id)


def test_right_answers_score_full_marks(monkeypatch):
    for case_id in files.case_ids():
        for result in run(monkeypatch, case_id):
            assert result["suggestion"] == result["wanted"]
            assert result.get("facts_wrong", []) == [] and result.get("rules_right", True) and result.get("gaps_right", True)


def test_a_misread_value_and_a_missed_flag_are_counted(monkeypatch):
    def careless(documents):
        reading, call = fake_agents.read_submission(documents)
        cause = next(f for f in reading.facts if f.fact == "claim_cause")
        cause.value = "fire"
        reading.flagged_text = []
        return reading, call

    result = run(monkeypatch, "06-kessler-machine-shop", careless)[0]
    assert len(result["facts_wrong"]) == 1 and not result["flag_right"]
    assert "claim_cause#1" in score.report([result], 1)
