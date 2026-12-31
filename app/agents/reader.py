"""The reader agent. It has no tools: it returns a list, and the app does the rest."""
from langsmith import traceable

from ..domain import CallInfo, Document, Reading, defang
from . import client


@traceable(name="Reader agent")
def read_submission(documents: list[Document]) -> tuple[Reading, CallInfo]:
    """Reader agent: broker files in, facts with sources out."""
    parts = []
    for document in documents:
        body = "\n".join(f"[{label}] {defang(text)}" for label, text in document.pieces.items())
        parts.append(f'<file name="{document.name}">\n{body}\n</file>')
    return client.ask("Reader agent", "reader", "\n\n".join(parts), Reading)
