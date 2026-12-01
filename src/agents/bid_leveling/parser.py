"""Bid Document Ingestion and Deterministic Table Parser.

Supports CSV, XLSX, TXT, and PDF bid submissions.
"""

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.agents.spec_compliance.parser import read_document_text


@dataclass
class BidLineItem:
    """Single deterministic line item extracted from a bid."""

    description: str
    quantity: float
    unit: str
    unit_price_usd: float
    total_price_usd: float
    notes: str = ""
    locator: str = ""


@dataclass
class ParsedBid:
    """Structured representation of a subcontractor's bid."""

    vendor: str
    file_name: str
    raw_text: str
    line_items: list[BidLineItem] = field(default_factory=list)
    is_structured_table: bool = False


def parse_bid_file(file_path: str | Path) -> ParsedBid:
    """Parse a bid file (CSV, XLSX, TXT, or PDF) into a ParsedBid."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Bid file not found: {file_path}")

    suffix = path.suffix.lower()
    if suffix in (".csv", ".xlsx", ".xls"):
        df = pd.read_csv(path) if suffix == ".csv" else pd.read_excel(path)
        raw_text = df.to_csv(index=False)
        vendor = str(df["vendor"].iloc[0]) if "vendor" in df.columns and len(df) > 0 else path.stem
        items: list[BidLineItem] = []

        for idx, row in df.iterrows():
            desc = str(row.get("line_item", row.get("description", f"Item {idx + 1}")))
            qty = float(row.get("quantity", 1.0) or 0.0)
            unit = str(row.get("unit", "LS"))
            unit_price = float(row.get("unit_price_usd", 0.0) or 0.0)
            total_price = float(row.get("total_price_usd", qty * unit_price) or 0.0)
            notes = str(row.get("notes", "")) if pd.notna(row.get("notes", "")) else ""

            items.append(
                BidLineItem(
                    description=desc,
                    quantity=qty,
                    unit=unit,
                    unit_price_usd=unit_price,
                    total_price_usd=total_price,
                    notes=notes,
                    locator=f"{path.name}, row {idx + 2}",
                )
            )

        return ParsedBid(
            vendor=vendor,
            file_name=path.name,
            raw_text=raw_text,
            line_items=items,
            is_structured_table=True,
        )

    # Unstructured TXT or PDF
    raw_text, _ = read_document_text(path)
    vendor = path.stem.replace("bid_", "").replace("_", " ").title()
    for line in raw_text.splitlines():
        if line.upper().startswith("PROPOSAL:") or line.upper().startswith("VENDOR:"):
            vendor = line.split(":", 1)[1].strip()
            break

    return ParsedBid(
        vendor=vendor,
        file_name=path.name,
        raw_text=raw_text,
        line_items=[],
        is_structured_table=False,
    )
