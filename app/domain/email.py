"""The email to the broker."""
from .facts import Facts


def broker_email(facts: Facts, gaps: list[dict]) -> str:
    """A draft that names exactly the open items. Written by code so that none is left out."""
    lines = []
    for gap in gaps:
        if gap["kind"] == "missing":
            lines.append(f"- {gap['label']}: this isn't in the files we received.")
        else:
            seen = "; ".join(f"{v['value']} ({v['source']})" for v in gap["values"])
            lines.append(f"- {gap['label']}: the files show different figures. {seen}. Which is right?")
    name = facts.get("insured_name") or "recent"
    return (f"Subject: {name}: details needed\n\nHello,\n\nThank you for the {name} submission. "
            f"Before an underwriter can review it, please confirm:\n\n" + "\n".join(lines) +
            "\n\nThank you,\nTarnfield Commercial Insurance")
