"""The eight guide rules and the suggestion that follows from them. The numbers are in config/rules.toml."""
from ..settings import RULES
from .facts import Facts

TITLES = {1: "Business type", 2: "State", 3: "Total insured value", 4: "Underwriter's authority",
          5: "Sprinklers", 6: "Year built", 7: "Claims", 8: "Start date"}
IF_NOT_MET = {1: "decline", 2: "decline", 3: "decline", 4: "refer", 5: "decline", 6: "refer", 7: "refer", 8: "refer"}


def apply_rules(facts: Facts) -> list[dict]:
    results = []
    place, claims, limit = RULES["location"], RULES["claims"], RULES["limits"]["underwriter"]

    def add(rule: int, met: bool | None, detail: str, keys: list[str]):
        result = "unclear" if met is None else "met" if met else "not met"
        results.append({"rule": rule, "title": TITLES[rule], "result": result, "detail": detail,
                        "facts": keys, "if_not_met": IF_NOT_MET[rule]})

    each = lambda name: [f"{name}#{n}" for n in facts.locations]
    values = lambda name: [facts.get(key) for key in each(name)]

    # Code only recognises the guide's own wording. Any other wording is left for the review agent.
    business = facts.get("business_type")
    known = business and business.casefold().rstrip("s") in [b.rstrip("s") for b in RULES["business"]["types"]]
    add(1, True if known else None, business or "Not found", ["business_type"])

    states = [p[-2:] if p else None for p in values("place")]
    outside = [s for s in states if s and s not in place["states"]]
    add(2, False if outside else None if None in states or not states else True,
        ", ".join(sorted({s for s in states if s})) or "Not found", each("place"))

    total = facts.total()
    text = f"${total:,}" if total is not None else "No agreed total"
    add(3, None if total is None else total >= RULES["total"]["minimum"], text, ["stated_total"])
    add(4, None if total is None else total <= limit, f"{text} against a limit of ${limit:,}", ["stated_total"])

    furniture = bool(business) and place["sprinklers_always_for"] in business.casefold()
    without, unknown = [], not facts.locations or business is None
    for n in facts.locations:
        value, has = facts.number(f"insured_value#{n}"), facts.get(f"sprinklers#{n}")
        needed = furniture or (value is not None and value > place["sprinklers_above_value"])
        if needed and has == "no":
            without.append(facts.get(f"place#{n}") or f"location {n}")
        elif has is None and (needed or value is None) or has == "no" and value is None:
            unknown = True
    add(5, False if without else None if unknown else True,
        f"None at {', '.join(without)}" if without else "Not known for every location" if unknown else "In place wherever the guide requires them",
        ["business_type", *each("insured_value"), *each("sprinklers")])

    years = values("year_built")
    old = [y for y in years if y and int(y) < place["earliest_year_built"]]
    add(6, False if old else None if None in years or not years else True,
        f"Oldest is {min(y for y in years if y)}" if any(years) else "Not found", each("year_built"))

    paid = facts.recent_claims()
    add(7, None if paid is None else len(paid) <= claims["most"] and sum(paid) <= claims["most_paid"],
        "Not found" if paid is None else f"{len(paid)} in {claims["years"]} years, ${sum(paid):,} paid",
        [f"claim_paid#{n}" for n in facts.claims] or ["no_claims"])

    days = facts.days_to_start()
    add(8, None if days is None else RULES["start_date"]["soonest_days"] <= days <= RULES["start_date"]["latest_days"],
        "Not found" if days is None else f"{days} days after the submission was received", ["received_date", "start_date"])
    return results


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
