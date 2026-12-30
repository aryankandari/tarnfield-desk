"""Who may do what. Every action from the screens passes through here on the server."""
from .checks import Facts
from .config import PEOPLE, SENIOR_LIMIT, UNDERWRITER_LIMIT

# Quoting when one of these guide rules isn't met is an exception, which must be referred whatever its size.
# Rules 7 and 8 (claims, start date) only affect the suggestion.
EXCEPTION_RULES = (1, 2, 3, 5, 6)


class NotAllowed(Exception):
    pass


def check_assistant(person: dict):
    if person["role"] != "assistant":
        raise NotAllowed("Only an underwriting assistant can check or change the facts.")


def check_decision(person: dict, status: str, state: dict, facts: Facts, choice: str, reason: str, refer_to: str):
    """Raises NotAllowed unless this person may make this decision now."""
    if not reason.strip():
        raise NotAllowed("Write the reason for your decision.")
    if choice not in ("quote", "decline", "refer", "return"):
        raise NotAllowed("Choose quote, decline or refer.")

    referred_to = state.get("referred_to")
    if referred_to:
        if person["name"] != referred_to:
            raise NotAllowed(f"This submission was referred to {referred_to}, who decides it.")
        if choice == "refer":
            raise NotAllowed("A referred submission needs a quote or decline decision.")
    elif person["role"] != "underwriter":
        raise NotAllowed("Only an underwriter can decide this submission.")

    if choice == "return":
        if status == "decided":
            raise NotAllowed("A decided submission can't go back to the assistant.")
        return
    if choice == "refer" and refer_to not in higher_authority(facts):
        raise NotAllowed("Choose who to refer this to: " + " or ".join(higher_authority(facts)) + ".")
    if choice == "quote" and not referred_to:
        blocks = why_no_quote(state, facts)
        if blocks:
            raise NotAllowed("You can't quote this. " + " ".join(blocks) + " You can refer or decline it.")


def why_no_quote(state: dict, facts: Facts) -> list[str]:
    """What stops an underwriter from quoting this themselves. Empty when nothing does."""
    blocks, total = [], facts.total()
    if total is None:
        blocks.append("There is no agreed total insured value.")
    elif total > UNDERWRITER_LIMIT:
        blocks.append(f"The total of ${total:,} is above an underwriter's ${UNDERWRITER_LIMIT:,} limit.")
    for rule in state["review"]["rules"]:
        if rule["rule"] in EXCEPTION_RULES and rule["result"] != "met":
            blocks.append(f"Rule {rule['rule']} ({rule['title'].lower()}) is {rule['result']}, so a quote would be an exception to the guide.")
    return blocks


def higher_authority(facts: Facts) -> list[str]:
    """Who may decide a referral: a senior underwriter up to their limit, then the Chief Underwriting Officer."""
    total = facts.total()
    role = "chief" if total is None or total > SENIOR_LIMIT else "senior"
    return [p["name"] for p in PEOPLE.values() if p["role"] == role]
