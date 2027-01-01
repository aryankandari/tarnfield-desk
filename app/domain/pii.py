"""Keeps personal details away from the model.

Before a call, each detail is swapped for a placeholder: "Call Marcy Doyle on (614) 555-0142" becomes
"Call [PERSON_1] on [PHONE_1]". Afterwards the real words are put back into the model's answer.
The list of swaps lives only in memory, for one call.

Two finders work together, both on this machine:
- Patterns find what has a fixed shape (emails, phones, ID numbers) and names in their usual places.
- spaCy, a small language tool, finds names in ordinary sentences. It sends nothing out.

Hiding too much does little harm, because every swap is undone. Hiding too little does, so when in doubt, hide.
"""
import re
from collections import Counter
from functools import lru_cache

import spacy

_WORD = r"[A-Z\u00c0-\u00de][\w'\u2019-]+"
_NAME = rf"(?:[A-Z]\.|{_WORD})(?: (?:[A-Z]\.|(?:(?:van|von|der|den|de|del|di|la|le|bin) )*{_WORD})){{0,3}}"
_DATE = r"(?:[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})"
_SIGN_OFF = r"(?i:(?:(?:kind|best|warm) )?regards|sincerely|respectfully|yours truly|best wishes|best|cheers|many thanks|thanks|thank you)"

# Where names usually stand: under a sign-off, after a label, after a title.
NAMES = [re.compile(p, re.M) for p in (
    rf"^{_SIGN_OFF},?[ ]*\n[ ]*({_NAME})[ ]*(?:,.*)?$",
    rf"^{_SIGN_OFF}[ ]*[,\u2013\u2014-][ ]*({_NAME})",
    rf"\b(?i:contact|claimant|injured party|insured person|witness|driver|attention|attn|prepared by|signed by|signed|dear)(?i: name| person)?:?[ ]+({_NAME})",
    rf"\b(?i:name|owner|from|cc|manager|director|employee|tenant|guest|patient|adjuster):[ ]+({_NAME})",
    r"\b(?i:contact|name)(?i: name| person)?:[ ]+([a-z][\w'\u2019-]+ [a-z][\w'\u2019-]+)",
    rf"\b(?:Mr|Mrs|Ms|Miss|Dr)\.?[ ]({_NAME})",
)]

# When a pattern has a group, only the group is hidden, so the label before it stays readable.
PATTERNS = [(kind, re.compile(p)) for kind, p in (
    ("EMAIL", r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+"),
    ("EMAIL", r"\b[\w.+-]+ ?(?:\(at\)|\[at\]|\bat\b) ?[\w-]+ ?(?:\(dot\)|\[dot\]|\bdot\b) ?\w+"),
    ("LINK", r"(?:https?://|www\.|\b(?:linkedin|facebook|instagram)\.com/)\S+"),
    ("BIRTH_DATE", rf"\b(?i:born(?: on)?|date of birth|birth date|d\.?o\.?b\.?)[ :]*({_DATE})"),
    ("AGE", r"\b(?i:aged?)[ :]+(\d{1,3})\b"),
    ("AGE", r"\b(\d{1,3})[- ]years?[- ]old (?=(?i:man|woman|male|female|worker|employee|guest|visitor|claimant|driver|customer|child|boy|girl)\b)"),
    ("HEALTH", r"\b(?i:diabet\w+|cancer|hiv|asthma\w*|pregnan\w+|depress(?:ion|ive)|anxiety|epilep\w+|dementia|heart (?:condition|disease|attack)|"
               r"(?:mental|medical) (?:illness|condition|history)|disabilit\w+|(?:prior|previous|pre-existing) (?:\w+ )?(?:injury|condition|surgery))\b"),
    ("ID", r"\b(?i:ssn|social security|ein|fein|tax id|account|acct|routing|iban|passport|licen[cs]e)(?i: number| no\.?| #)?[ :#]+((?=[A-Z-]*\d)[A-Z0-9][A-Z0-9-]{4,})\b"),
    ("ID", r"\b(?i:registration|reg|plate|vin)(?i: number| no\.?| #)?[ :#]+([A-Z0-9]{17}|[A-Z]{1,4}[ -]?\d{2,5}|\d{1,4}[ -]?[A-Z]{1,4})\b"),
    ("ID", r"(?<![\d-])\d{3}[- ]\d{2}[- ]\d{4}(?![\d-])"),                # social security
    ("ID", r"(?<![\d-])\d{2}-\d{7}(?![\d-])"),                         # employer tax number
    ("CARD", r"(?<![\d$,.])\d(?:[ -]?\d){12,18}(?!\d)"),
    ("PHONE", r"(?<![\d$,.])(?:\+?1[ .-]?)?(?:\(\d{3}\)\s?|\d{3}[ .-])\d{3}[ .-]\d{4}(?!\d)"),
    ("PHONE", r"\+\d{1,3}(?:[ .-]?\d){7,12}(?!\d)"),
    ("PHONE", r"(?<![\d$,.])\d{3}[.-]\d{4}(?!\d)"),
    ("PHONE", r"(?<![\d$,.])\d{10}(?!\d)"),
    ("PHONE", r"\b(?i:tel|telephone|phone|cell|mobile|fax|ring|call)[.:]? (\d{3} \d{4})(?!\d)"),
    ("ADDRESS", r"\b(?i:p\.? ?o\.? box) \w+"),
    ("ADDRESS", r"\b\d{1,6} (?:[NSEW]\.? )?(?:[A-Z][\w'\u2019]+ ){1,4}(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Court|Ct|Way|Highway|Hwy|Parkway|Pkwy)\b\.?"),
    ("ADDRESS", r"\b\d{1,6} (?:[a-z'\u2019]+ ){1,2}(?:street|avenue|road|drive|lane|boulevard)\b"),
    ("ADDRESS", r"(?<=, [A-Z]{2} )\d{5}(?:-\d{4})?\b"),                  # zip code
)]
KINDS = {"PERSON": "name", "EMAIL": "email", "LINK": "web link", "PHONE": "phone number", "ID": "ID number", "CARD": "card number",
         "BIRTH_DATE": "birth date", "AGE": "age", "HEALTH": "health detail", "ADDRESS": "address detail"}


# What spaCy sometimes takes for a person: file names and companies.
NOT_PEOPLE = re.compile(r"\.\w{2,4}$|\b(?:Brokerage|Partners|Works|Hotels?|Furniture|Storage|Foods|Shop|Risk|Insurance|Group|Services|Company|Co|Inc|LLC|Ltd)\.?$")
TOWN = re.compile(r"^(.+), [A-Z]{2}$", re.M)   # a line or cell that is only a town and state


@lru_cache(maxsize=1)
def name_finder():
    """spaCy's small English model. Loaded once, when the app starts."""
    return spacy.load("en_core_web_sm", disable=["parser", "lemmatizer", "attribute_ruler"])


def _people(text: str) -> set[str]:
    """Names spaCy finds, reading the text as a whole and line by line, since forms aren't sentences."""
    found = {entity.text for doc in name_finder().pipe([text, *text.splitlines()]) for entity in doc.ents if entity.label_ == "PERSON"}
    lines = {re.sub(r"['\u2019]s$", "", line.strip(" .,:;-")) for name in found for line in name.splitlines()}
    return {line for line in lines if len(line) > 1 and not re.search(r"\d", line) and not NOT_PEOPLE.search(line)}


# Looser than the patterns above, for the last check before a call.
LEFTOVERS = [("an email address", re.compile(r"\S@\S")), ("an ID number", re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)|(?<![\d$,.])\d{10,}")),
             ("a phone number", re.compile(r"(?<![\d$,.])\d{3}[.-]\d{4}(?!\d)"))]


class Hider:
    """The swaps for one call. Given every text first, so a name found in one file is hidden in all of them."""

    def __init__(self, texts: list[str]):
        self.real: dict[str, str] = {}   # placeholder -> the real words
        names = {m for text in texts for pattern in NAMES for m in pattern.findall(text)}
        towns = {town for text in texts for town in TOWN.findall(text)}
        names |= {name for text in texts for name in _people(text)} - towns
        parts = {part for name in names for part in name.split() if len(part) > 1 and part[0].isupper() and not part.endswith(".")}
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
                return m[0][:m.start(1) - m.start()] + self._placeholder(kind, m[1]) + m[0][m.end(1) - m.start():]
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
