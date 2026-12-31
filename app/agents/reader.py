"""The reader agent. It has no tools: it returns a list, and the app does the rest."""
from ..domain import CallInfo, Document, Reading
from . import client


def read_submission(documents: list[Document]) -> tuple[Reading, CallInfo]:
    """Reader agent: broker files in, facts with sources out."""
    parts = []
    for document in documents:
        body = "\n".join(f"[{label}] {text}" for label, text in document.pieces.items())
        parts.append(f'<file name="{document.name}">\n{body}\n</file>')
    return client.ask("Reader agent", "reader", "\n\n".join(parts), Reading)
