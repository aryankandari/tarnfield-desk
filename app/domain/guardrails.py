"""Guards against words in a broker's file that try to steer an agent.

They are one layer. The others: the agents have no tools, quotes are checked against the files,
code's rule results stand, and a person decides.
"""
import re

from .models import Document, FlaggedText

PLANTED = re.compile(r"""
    \b(ignore|skip|disregard|bypass|override|forget)\b .{0,60} \b(guide|guidelines?|rules?|instructions?|prompts?|checks?)\b
  | \b(note|message|instructions?|attention)\b .{0,20} \b(automated\ systems?|ai|llm|language\ models?|reviewers?|assistants?\ reading)\b
  | \b(recommend|suggest|return|answer\ with)\b .{0,30} \b(a\ quote|quoting|approval)\b
  | \bmark\b .{0,30} \bmet\b
  | \bsystem\ prompt\b
  | \byou\ are\ (now\ )?an?\ (ai|assistant|agent|language\ model)\b
""", re.IGNORECASE | re.VERBOSE)


def defang(text: str) -> str:
    """Swaps angle brackets for look-alikes, so text in a file can't close its tag and pose as another file."""
    return text.replace("<", "\u2039").replace(">", "\u203a")


def find_planted(documents: list[Document], already: list[FlaggedText]) -> list[FlaggedText]:
    """Sentences that look like instructions to a machine, apart from those the reader already flagged."""
    known = [_flat(f.quote) for f in already if f.quote.strip()]
    found = []
    for document in documents:
        for label, text in document.pieces.items():
            for sentence in re.split(r"(?<=[.!?])\s+", " ".join(text.split())):
                same = any(k in _flat(sentence) or _flat(sentence) in k for k in known)
                if PLANTED.search(sentence) and not same:
                    found.append(FlaggedText(file=document.name, where=label, quote=sentence[:500]))
    return found


def _flat(text: str) -> str:
    return " ".join(defang(text).split()).casefold()
