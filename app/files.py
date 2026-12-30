"""Opens a broker's files and splits them into labelled pieces of text.

A piece is a PDF page or a spreadsheet cell. The labels are what a fact's source points to.
Only files directly inside a sample's own folder can be opened, so nothing outside it
(the scoring key, for one) can reach an agent.
"""
import hashlib
from dataclasses import dataclass

import pdfplumber
from openpyxl import load_workbook

from .config import SAMPLES


@dataclass
class Document:
    name: str
    sha256: str
    pieces: dict[str, str]  # label -> text


def case_ids() -> list[str]:
    return sorted(p.name for p in SAMPLES.iterdir() if p.is_dir())


def path_for(case_id: str, name: str):
    """The file's path, or None. Compares against a listing, so '../' can't escape the folder."""
    if case_id not in case_ids():
        return None
    folder = SAMPLES / case_id
    for path in [*folder.glob("*.*"), *folder.glob("replies/*.*")]:
        if path.name == name:
            return path
    return None


def broker_files(case_id: str) -> list[Document]:
    """The files that arrived with the submission. A later broker reply is not included."""
    if case_id not in case_ids():
        raise ValueError(f"Unknown sample {case_id}")
    paths = sorted(p for p in (SAMPLES / case_id).iterdir() if p.suffix in (".pdf", ".xlsx"))
    return [open_file(p) for p in paths]


def reply_files(case_id: str) -> list[Document]:
    return [open_file(p) for p in sorted((SAMPLES / case_id).glob("replies/*.pdf"))]


def open_file(path) -> Document:
    pieces = _pdf(path) if path.suffix == ".pdf" else _sheet(path)
    return Document(path.name, hashlib.sha256(path.read_bytes()).hexdigest(), pieces)


def _pdf(path) -> dict[str, str]:
    with pdfplumber.open(path) as pdf:
        return {f"page {n}": page.extract_text() or "" for n, page in enumerate(pdf.pages, 1)}


def _sheet(path) -> dict[str, str]:
    pieces = {}
    for sheet in load_workbook(path, data_only=True):
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value is not None:
                    pieces[f"{sheet.title}!{cell.coordinate}"] = str(cell.value)
    return pieces
