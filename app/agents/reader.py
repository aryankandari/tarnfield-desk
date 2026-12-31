"""The reader agent. It has no tools: it returns a list, and the app does the rest."""
from langsmith import traceable

from ..domain import CallInfo, Document, Hider, Reading, defang
from . import client


@traceable(name="Reader agent")
def read_submission(documents: list[Document]) -> tuple[Reading, CallInfo]:
    """Reader agent: broker files in, facts with sources out. The model never gets the personal details."""
    hider = Hider([text for document in documents for text in document.pieces.values()])
    parts = []
    for document in documents:
        body = "\n".join(f"[{label}] {defang(hider.hide(text))}" for label, text in document.pieces.items())
        parts.append(f'<file name="{document.name}">\n{body}\n</file>')
    answer, call = client.ask("Reader agent", "reader", "\n\n".join(parts), Reading)
    return Reading(**hider.restore(answer.model_dump())), call.model_copy(update={"hidden": hider.counts()})
