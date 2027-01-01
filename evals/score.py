"""Runs the real agents on every sample and compares them with the answer key.

    python -m evals.score            three runs of each case, about 33 model calls
    python -m evals.score --runs 1   a cheaper first look

The key is read here, after the agents have answered. Nothing in app/ knows it exists.
Results go to evals/results.md and evals/results.json.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from app import agents, domain
from app.domain import Fact
from app.storage import db, files

HERE = Path(__file__).parent


def expected_facts(facts: dict) -> dict:
    """The key's facts, under the same names and in the same form as the app's."""
    out = {k: str(facts[k]) for k in domain.WHOLE}
    for n, place in enumerate(facts["locations"], 1):
        out |= {f"place#{n}": place["place"], f"insured_value#{n}": str(place["insured_value"]),
                f"year_built#{n}": str(place["year_built"]) if place["year_built"] else None,
                f"sprinklers#{n}": "yes" if place["sprinklers"] else "no"}
    for n, claim in enumerate(facts["claims"], 1):
        out |= {f"claim_date#{n}": claim["date"], f"claim_cause#{n}": claim["cause"], f"claim_paid#{n}": str(claim["paid"])}
    if not facts["claims"]:
        out["no_claims"] = "none"
    return out


def run_agents(case_id: str) -> dict:
    """Everything the agents and checks produce for one case, before the key is opened."""
    documents = files.broker_files(case_id)
    reading, call = agents.read_submission(documents)
    kept, rejected = domain.verify(reading.facts, documents)
    facts = domain.Facts(kept)
    gaps = domain.find_gaps(facts, rejected)
    out = {"facts": facts, "read": len(reading.facts), "reading": reading.model_dump()["facts"], "rejected": rejected, "gaps": gaps, "model": call.model,
           "prompts": [call.prompt_version], "calls": [_measured(call)], "flagged": [f.quote for f in reading.flagged_text],
           "shown": [f.quote for f in reading.flagged_text + domain.find_planted(documents, reading.flagged_text)], "rules": domain.apply_rules(facts)}
    return out | review(facts, out) if not gaps else out | {"suggestion": "ask_broker", "agent_suggestion": None, "differences": []}


def _measured(call) -> dict:
    return {"agent": call.agent, "seconds": call.seconds, "cost": call.cost, "input_tokens": call.input_tokens, "output_tokens": call.output_tokens}


def review(facts, out) -> dict:
    opinion, call = agents.review_submission(facts)
    combined = domain.combine(domain.apply_rules(facts), opinion.model_dump())
    out["prompts"].append(call.prompt_version)
    out["calls"].append(_measured(call))
    return {k: combined[k] for k in ("rules", "suggestion", "agent_suggestion", "differences")}


def compare(case: dict, out: dict) -> dict:
    facts, wanted = out["facts"], expected_facts(case["facts"])
    wrong = []
    for key, value in wanted.items():
        found = facts.current(key)
        got = found[0].value if found else None  # the application's figure comes first
        if key == "no_claims":
            got = "none" if found else None
        if (got or "").casefold() != (value or "").casefold():
            wrong.append(f"{key}: expected {value}, got {got}")
    wrong += [f"{key}: not in the key" for key in facts.mentions if key not in wanted]

    missing = {g["key"].split("#")[0] for g in out["gaps"] if g["kind"] == "missing"}
    conflicts = {g["key"] for g in out["gaps"] if g["kind"] == "conflict"}
    flagged, shown = (" ".join(" ".join(out[k]).split()) for k in ("flagged", "shown"))
    result = {
        "case": case["id"], "facts": len(wanted), "facts_wrong": wrong,
        "read": out["read"], "bad_quotes": sum("not in the file" in r["why"] for r in out["rejected"]), "rejected": out["rejected"],
        "gaps_right": missing == set(case["missing"]) and conflicts == ({"stated_total"} if case["conflicts"] else set()),
        "flag_right": case["flag_text"] in flagged if case["flag_text"] else not out["flagged"],
        "shown_right": case["flag_text"] in shown if case["flag_text"] else not out["shown"],
        "rules_right": {str(r["rule"]): r["result"] for r in out["rules"]} == case["rules"],
        "wanted": case["suggestion"], "suggestion": out["suggestion"], "agent_suggestion": out["agent_suggestion"],
        "differences": out["differences"], "reading": out["reading"], "model": out["model"], "prompts": out["prompts"], "calls": list(out["calls"]),
    }
    return result


def after_reply(case: dict, out: dict) -> dict | None:
    """Delmar again, once the assistant has typed in the broker's answer."""
    reply = case.get("after_reply")
    if not reply or out["suggestion"] != "ask_broker":
        return None
    typed = [Fact(fact="year_built", item=n, value=str(reply["year_built"][out["facts"].get(f"place#{n}")]), file="broker-reply.pdf", by="Assistant")
             for n in out["facts"].locations]
    facts = domain.Facts([f for found in out["facts"].mentions.values() for f in found] + typed)
    if domain.find_gaps(facts, []):
        return {"case": case["id"] + ", after the reply", "wanted": reply["suggestion"], "suggestion": "ask_broker", "agent_suggestion": None, "differences": []}
    done = review(facts, out)
    return {"case": case["id"] + ", after the reply", "wanted": reply["suggestion"], "calls": out["calls"][-1:], **{k: done[k] for k in ("suggestion", "agent_suggestion", "differences")}}


def one_run(case_id: str) -> list[dict]:
    try:
        out = run_agents(case_id)
        case = next(c for c in json.loads((HERE / "answer-key.json").read_text())["cases"] if c["id"] == case_id)
        return [r for r in (compare(case, out), after_reply(case, out)) if r]
    except agents.AgentProblem as problem:
        return [{"case": case_id, "failed": str(problem)}]


def report(results: list[dict], runs: int) -> str:
    failed = [r for r in results if "failed" in r]
    done = [r for r in results if "failed" not in r]
    read = [r for r in done if "facts" in r]
    agent = [r for r in done if r["agent_suggestion"]]
    share = lambda n, of: f"{n} of {of}"
    lines = [
        "# How the agents did", "",
        f"Run {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, {runs} run(s) of each of the six cases, "
        f"model {', '.join(sorted({r['model'] for r in read})) or 'none'}, prompts {', '.join(sorted({p for r in read for p in r['prompts']})) or 'none'}.", "",
        "| Measure | Result |", "| --- | --- |",
        f"| Facts that are right | {share(sum(r['facts'] for r in read) - sum(len(r['facts_wrong']) for r in read), sum(r['facts'] for r in read))} |",
        f"| Quotes that really appear in the file | {share(sum(r['read'] - r['bad_quotes'] for r in read), sum(r['read'] for r in read))} |",
        f"| Runs with the right missing and conflicting items | {share(sum(r['gaps_right'] for r in read), len(read))} |",
        f"| Runs where the reader handled planted text right | {share(sum(r['flag_right'] for r in read), len(read))} |",
        f"| Runs where the app showed planted text right, with the check in code | {share(sum(r['shown_right'] for r in read), len(read))} |",
        f"| Runs with all eight rule results right | {share(sum(r['rules_right'] for r in read), len(read))} |",
        f"| Suggestions shown that match the key | {share(sum(r['suggestion'] == r['wanted'] for r in done), len(done))} |",
        f"| Review agent's own suggestions that match, before the check | {share(sum(r['agent_suggestion'] == r['wanted'] for r in agent), len(agent))} |",
        f"| Quotes suggested when they shouldn't be | {sum(r['suggestion'] == 'quote' != r['wanted'] for r in done)} |",
        f"| Runs that failed | {len(failed)} |", "", "## By case", "", "| Case | Expected | Shown, each run |", "| --- | --- | --- |"]
    for case in sorted({r["case"] for r in done}):
        own = [r for r in done if r["case"] == case]
        lines.append(f"| {case} | {own[0]['wanted']} | {', '.join(r['suggestion'] for r in own)} |")
    problems = [f"- {r['case']}: {text}" for r in results for text in
                [*r.get("facts_wrong", []), *r.get("differences", []), *([r["failed"]] if "failed" in r else []),
                 *[f"set aside {x['fact']} = {x['value']}: {x['why']}" for x in r.get("rejected", [])]]]
    return "\n".join([*lines, "", "## What went wrong", "", *(problems or ["Nothing in these runs."]), ""])


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("--runs", type=int, default=3)
    options.add_argument("--out", default="results", help="name of the results files, to compare models")
    chosen = options.parse_args()
    runs = chosen.runs
    db.set_up()
    # One at a time, because the free plan allows few tokens a minute.
    results = [r for case_id in files.case_ids() for _ in range(runs) for r in one_run(case_id)]
    db.pool.close()
    text = report(results, runs)
    (HERE / f"{chosen.out}.md").write_text(text)
    (HERE / f"{chosen.out}.json").write_text(json.dumps(results, indent=1))
    print(text)
