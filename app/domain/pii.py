"""Keeps personal details away from the model.

Before a call, each detail is swapped for a placeholder: "Call Marcy Doyle on (614) 555-0142" becomes
"Call [PERSON_1] on [PHONE_1]". Afterwards the real words are put back into the model's answer.
The list of swaps lives only in memory, for one call.

Emails, phones and ID numbers follow patterns, so code finds them reliably. Names are found where letters
and forms usually put them. A name in the middle of an ordinary sentence can be missed.
"""
import re
from collections import Counter

_NAME = r"[A-Z\u00c0-\u00de][\w'\u2019-]+(?: [A-Z]\.)?(?: [A-Z\u00c0-\u00de][\w'\u2019-]+){0,2}"
_DATE = r"(?:[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2})"

# Where names usually stand: under a sign-off, after a label, after a title.
NAMES = [re.compile(p, re.M) for p in (
    rf"^(?i:(?:(?:kind|best|warm) )?regards|sincerely|yours truly|best wishes|many thanks|thanks|thank you),?[ ]*\n[ ]*({_NAME})[ ]*$",
    rf"\b(?i:contact|claimant|injured party|insured person|witness|driver|attention|attn|prepared by|signed by|signed)(?i: name| person)?:?[ ]+({_NAME})",
    rf"\b(?:Mr|Mrs|Ms|Miss|Dr)\.?[ ]({_NAME})",
)]

# When a pattern has a group, only the group is hidden, so the label before it stays readable.
PATTERNS = [(kind, re.compile(p)) for kind, p in (
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("BIRTH_DATE", rf"\b(?i:born(?: on)?|date of birth|birth date|d\.?o\.?b\.?)[ :]*({_DATE})"),
    ("ID", r"\b(?i:ssn|social security|ein|fein|tax id|account|acct|routing|iban|passport|licen[cs]e)(?i: number| no\.?| #)?[ :#]+((?=[A-Z-]*\d)[A-Z0-9][A-Z0-9-]{4,})\b"),
    ("ID", r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])"),                   # social security
    ("ID", r"(?<![\d-])\d{2}-\d{7}(?![\d-])"),                         # employer tax number
    ("CARD", r"(?<![\d$,.])\d(?:[ -]?\d){12,18}(?!\d)"),
    ("PHONE", r"(?<![\d$,.])(?:\+?1[ .-]?)?(?:\(\d{3}\) ?|\d{3}[ .-])\d{3}[ .-]\d{4}(?!\d)"),
    ("PHONE", r"\+\d{1,3}(?:[ .-]?\d){7,12}(?!\d)"),
    ("PHONE", r"(?<![\d$,.])\d{3}[.-]\d{4}(?!\d)"),
    ("PHONE", r"(?<![\d$,.])\d{10}(?!\d)"),
    ("ADDRESS", r"\b\d{1,6} (?:[NSEW]\.? )?(?:[A-Z][\w'\u2019]+ ){1,4}(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Court|Ct|Way|Highway|Hwy|Parkway|Pkwy)\b\.?"),
)]
KINDS = {"PERSON": "name", "EMAIL": "email", "PHONE": "phone number", "ID": "ID number", "CARD": "card number",
         "BIRTH_DATE": "birth date", "ADDRESS": "street address"}

# Looser than the patterns above, for the last check before a call.
LEFTOVERS = [("an email address", re.compile(r"\S@\S")), ("an ID number", re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)|(?<![\d$,.])\d{10,}")),
             ("a phone number", re.compile(r"(?<![\d$,.])\d{3}[.-]\d{4}(?!\d)"))]


class Hider:
    """The swaps for one call. Given every text first, so a name found in one file is hidden in all of them."""

    def __init__(self, texts: list[str]):
        self.real: dict[str, str] = {}   # placeholder -> the real words
        names = {m for text in texts for pattern in NAMES for m in pattern.findall(text)}
        parts = {part for name in names for part in name.split() if len(part) > 1 and not part.endswith(".")}
        # Longest first, so "Marcy Doyle" is hidden whole before "Marcy" is looked for.
        ordered = sorted(names | parts, key=lambda n: (-len(n), n))
        self.names = re.compile(r"\b(?:" + "|".join(r"\s+".join(map(re.escape, n.split())) for n in ordered) + r")\b") if ordered else None

    def _placeholder(self, kind: str, words: str) -> str:
        for placeholder, real in self.real.items():
            if real == words and placeholder.startswith(f"[{kind}_"):
                return placeholder
        placeholder = f"[{kind}_{1 + sum(p.startswith(f'[{kind}_') for p in self.real)}]"
        self.real[placeholder] = words
        return placeholder

    def hide(self, text: str) -> str:
        for kind, pattern in PATTERNS:
            def swap(m, kind=kind):
                if not m.re.groups:
                    return self._placeholder(kind, m[0])
                return m[0][:m.start(1) - m.start()] + self._placeholder(kind, m[1])
            text = pattern.sub(swap, text)
        return self.names.sub(lambda m: self._placeholder("PERSON", m[0]), text) if self.names else text

    def restore(self, answer):
        """The answer with the real words put back, wherever text appears in it."""
        if isinstance(answer, str):
            return re.sub(r"\[(?:" + "|".join(KINDS) + r")_\d+\]", lambda m: self.real.get(m[0], m[0]), answer)
        if isinstance(answer, list):
            return [self.restore(item) for item in answer]
        if isinstance(answer, dict):
            return {key: self.restore(value) for key, value in answer.items()}
        return answer

    def counts(self) -> dict[str, int]:
        """How many details were hidden, by kind. Safe to keep: it doesn't say what they were."""
        return dict(Counter(KINDS[p[1:p.rindex("_")]] for p in self.real))


def leftovers(text: str) -> list[str]:
    """Kinds of personal detail that still seem to be in the text. A call with any is not made."""
    return [what for what, pattern in LEFTOVERS if pattern.search(text)]
