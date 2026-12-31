"""The facts the app knows about, and how their values are read and shown."""
import re
from datetime import date, datetime

LABELS = {
    "insured_name": "Insured name", "broker": "Broker", "business_type": "Business type",
    "cover_requested": "Cover requested", "received_date": "Date received", "start_date": "Start date",
    "stated_total": "Total insured value", "no_claims": "No claims statement",
    "place": "City and state", "insured_value": "Insured value", "year_built": "Year built",
    "sprinklers": "Sprinklers", "claim_date": "Date", "claim_cause": "Cause", "claim_paid": "Amount paid",
}
WHOLE = ["insured_name", "broker", "business_type", "cover_requested", "received_date", "start_date", "stated_total"]
PER_LOCATION = ["place", "insured_value", "year_built", "sprinklers"]
PER_CLAIM = ["claim_date", "claim_cause", "claim_paid"]
DATES, MONEY = {"received_date", "start_date", "claim_date"}, {"stated_total", "insured_value", "claim_paid"}

# Files word these differently without disagreeing ("a commercial printer", "Commercial printing"),
# so the application's wording is used and no conflict is raised.
WORDING_VARIES = {"broker", "business_type", "cover_requested", "claim_cause", "received_date"}


def parse(fact: str, text: str) -> str:
    """Turns a value into one standard form, or raises ValueError with a message a person can act on."""
    text = " ".join(str(text).split())
    if not text:
        raise ValueError(f"{LABELS[fact]} is empty.")
    if len(text) > 200:
        raise ValueError(f"{LABELS[fact]} is too long. Keep it under 200 characters.")
    if fact in DATES:
        for pattern in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(text, pattern).date().isoformat()
            except ValueError:
                pass
        raise ValueError(f"{LABELS[fact]} needs a date such as March 1, 2027.")
    if fact in MONEY:
        digits = re.sub(r"[$,\s]", "", text)
        if not digits.isdecimal():
            raise ValueError(f"{LABELS[fact]} needs a whole dollar amount such as $6,100,000.")
        return str(int(digits))
    if fact == "year_built":
        if not re.fullmatch(r"1[6-9]\d\d|20\d\d", text):
            raise ValueError("Year built needs a four-digit year such as 1996.")
        return text
    if fact == "sprinklers":
        if text.lower() not in ("yes", "no"):
            raise ValueError("Sprinklers needs yes or no.")
        return text.lower()
    if fact == "no_claims":
        # Any other words here could describe claims, and would be counted as having none.
        if text.lower() != "none":
            raise ValueError("Enter each claim's date, cause and amount, or tick that there were none.")
        return "none"
    if fact == "place":
        if not re.fullmatch(r".+, [A-Z]{2}", text):
            raise ValueError("City and state needs a form such as Toledo, OH.")
    return text


def show(fact: str, value: str | None) -> str:
    if value is None:
        return "Not found"
    if fact in MONEY:
        return f"${int(value):,}"
    if fact in DATES:
        day = date.fromisoformat(value)
        return f"{day:%B} {day.day}, {day.year}"
    return value.capitalize() if fact == "sprinklers" else value
