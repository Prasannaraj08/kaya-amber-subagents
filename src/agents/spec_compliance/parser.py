"""Specification and Submittal Document Parser.

Parses text and PDF construction documents into clean, locatable atomic clauses.
"""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AtomicRequirement:
    """An individual, verifiable requirement extracted from an engineering specification."""

    id: str
    section: str
    title: str
    text: str
    locator: str


def read_document_text(file_path: str | Path) -> tuple[str, list[tuple[int, str]]]:
    """Read document text and return full text and page-by-page text list.

    Returns:
        tuple of (full_text, [(page_number, page_text), ...])
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    # Plain text file
    if path.suffix.lower() in (".txt", ".md", ".csv"):
        text = path.read_text(encoding="utf-8")
        return text, [(1, text)]

    # PDF file
    if path.suffix.lower() == ".pdf":
        pages = []
        full_text = []
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(str(path))
            for i, page in enumerate(doc):
                page_text = page.get_text()
                pages.append((i + 1, page_text))
                full_text.append(page_text)
            return "\n\n".join(full_text), pages
        except Exception:  # noqa: BLE001
            # Fallback to pdfplumber
            import pdfplumber

            with pdfplumber.open(str(path)) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_text = page.extract_text() or ""
                    pages.append((i + 1, page_text))
                    full_text.append(page_text)
            return "\n\n".join(full_text), pages

    # Fallback to raw text read
    text = path.read_text(encoding="utf-8", errors="replace")
    return text, [(1, text)]


def extract_atomic_requirements(spec_text: str, file_name: str = "spec") -> list[AtomicRequirement]:
    """Split specification text into atomic requirements based on standard CSI numbering."""
    requirements: list[AtomicRequirement] = []
    lines = spec_text.splitlines()

    current_section = "General"
    current_title = ""
    req_counter = 1

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Check for section header (e.g. 2.1 RATINGS, PART 2 - PRODUCTS)
        section_match = re.match(r"^(\d+\.\d+|PART\s+\d+)\s*[-:]?\s*(.+)$", stripped)
        if section_match:
            current_section = section_match.group(1).strip()
            current_title = section_match.group(2).strip()
            continue

        # Check for clause requirement: e.g. "A. Enclosure: NEMA 3R..." or "- Nominal Voltage: 480V"
        clause_match = re.match(
            r"^([A-Z]\.|\d+\.|\-|\*)\s*(?:([A-Za-z\s]+)[:\-])?\s*(.+)$", stripped
        )
        if clause_match:
            letter = clause_match.group(1).strip()
            sub_title = (clause_match.group(2) or current_title).strip()
            body_text = clause_match.group(3).strip()

            req_id = f"REQ-{req_counter:03d}"
            req_counter += 1

            full_clause = f"{sub_title}: {body_text}" if sub_title else body_text
            locator = f"{file_name}, {current_section} clause {letter}"

            requirements.append(
                AtomicRequirement(
                    id=req_id,
                    section=current_section,
                    title=sub_title or "Requirement",
                    text=full_clause,
                    locator=locator,
                )
            )

    # If no structured clauses were detected, chunk by sentences
    if not requirements:
        sentences = [
            s.strip() for s in re.split(r"(?<=[.!?])\s+", spec_text) if len(s.strip()) > 15
        ]
        for idx, sentence in enumerate(sentences, start=1):
            requirements.append(
                AtomicRequirement(
                    id=f"REQ-{idx:03d}",
                    section="General",
                    title="Specification Clause",
                    text=sentence,
                    locator=f"{file_name}, clause {idx}",
                )
            )

    return requirements
