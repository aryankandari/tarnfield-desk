"""The reader agent. It has no tools: it returns a list, and the app does the rest."""
from langsmith import traceable

from ..domain import WHOLE, CallInfo, Document, Hider, Reading, defang
from . import client


def looks_cut_short(reading: Reading) -> bool:
    """Whether so much is missing that the reader probably stopped early. One or two gaps are normal."""
    found = {fact.fact for fact in reading.facts}
    return "insured_value" not in found or len(set(WHOLE) - found) > 2


@traceable(name="Reader agent")
def read_submission(documents: list[Document]) -> tuple[Reading, CallInfo]:
    """Reader agent: broker files in, facts with sources out. The model never gets the personal details."""
    hider = Hider([text for document in documents for text in document.pieces.values()])
    parts = []
    for document in documents:
        body = "\n".join(f"[{label}] {defang(hider.hide(text))}" for label, text in document.pieces.items())
        parts.append(f'<file name="{document.name}">\n{body}\n</file>')
    content = "\n\n".join(parts)
    answer, call = client.ask("Reader agent", "reader", content, Reading)
    if looks_cut_short(answer):
        again, second_call = client.ask("Reader agent", "reader", content, Reading)
        if len(again.facts) > len(answer.facts):
            answer, call = again, second_call
    return Reading(**hider.restore(answer.model_dump())), call.model_copy(update={"hidden": hider.counts()})
