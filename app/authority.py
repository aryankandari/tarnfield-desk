"""Who may do what. Every action from the screens passes through here on the server."""
from .checks import Facts
from .config import PEOPLE, UNDERWRITER_LIMIT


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
    if choice == "refer" and refer_to not in seniors():
        raise NotAllowed("Choose the senior underwriter to refer this to.")
    total = facts.total()
    over = total is None or total > UNDERWRITER_LIMIT
    if choice != "refer" and not referred_to and over:
        raise NotAllowed(f"The total insured value is above your ${UNDERWRITER_LIMIT:,} limit. You can only refer this submission.")


def seniors() -> list[str]:
    return [p["name"] for p in PEOPLE.values() if p["role"] == "senior"]
