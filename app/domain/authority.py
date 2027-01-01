"""Who may do what. Every action from the screens passes through here on the server."""
from ..settings import PEOPLE, RULES
from .facts import Facts


class NotAllowed(Exception):
    pass


def check_assistant(person: dict):
    if person["role"] != "assistant":
        raise NotAllowed("Only an underwriting assistant can do this.")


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


def check_feedback(person: dict, status: str, state: dict):
    """Only the people who decide on a suggestion may rate it."""
    if not state.get("review") or status not in ("ready to decide", "referred", "decided"):
        raise NotAllowed("There is no suggestion to give feedback on yet.")
    if person["role"] != "underwriter" and person["name"] != state.get("referred_to"):
        raise NotAllowed("Only an underwriter, or the person this was referred to, can rate the suggestion.")


def why_no_quote(state: dict, facts: Facts) -> list[str]:
    """What stops an underwriter from quoting this themselves. Empty when nothing does."""
    blocks, total = [], facts.total()
    if total is None:
        blocks.append("There is no agreed total insured value.")
    elif total > RULES["limits"]["underwriter"]:
        blocks.append(f"The total of ${total:,} is above an underwriter's ${RULES['limits']['underwriter']:,} limit.")
    for rule in state["review"]["rules"]:
        if rule["rule"] in RULES["exceptions"]["rules"] and rule["result"] != "met":
            blocks.append(f"Rule {rule['rule']} ({rule['title'].lower()}) is {rule['result']}, so a quote would be an exception to the guide.")
    return blocks


def higher_authority(facts: Facts) -> list[str]:
    """Who may decide a referral: a senior underwriter up to their limit, then the Chief Underwriting Officer."""
    total = facts.total()
    role = "chief" if total is None or total > RULES["limits"]["senior"] else "senior"
    return [p["name"] for p in PEOPLE.values() if p["role"] == role]
