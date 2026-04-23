"""Extract structured bank transactions from PDF statements.

Strategy:
1. If PDF is encrypted, decrypt with the provided password using pikepdf into an in-memory copy.
2. Use pdfplumber to pull tables first; if table extraction yields no rows, fall back to per-line
   regex parsing of the text layer.
3. Normalize rows into ParsedTransaction objects: (date, description, debit, credit).

The goal is to be robust across the most common statement layouts (HDFC, ICICI, SBI, Chase, BofA,
Amex, etc.). The parser is forgiving: it ignores headers/footers, merges wrapped description lines,
and treats values without an explicit debit/credit column as debits by default when parentheses or
a trailing "DR" mark the row.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

import pdfplumber
import pikepdf
from dateutil import parser as date_parser

logger = logging.getLogger(__name__)


class PDFPasswordRequired(Exception):
    """Raised when the PDF is encrypted and no (or a wrong) password was given."""


@dataclass
class ParsedTransaction:
    txn_date: date
    description: str
    debit: Decimal
    credit: Decimal


# --- date / amount parsing helpers ---------------------------------------------------------------

_DATE_RE = re.compile(
    r"""\b(
        \d{1,2}[-/\s](?:\d{1,2}|[A-Za-z]{3,9})[-/\s]\d{2,4}   # 12-Mar-2024, 12/03/24
      | [A-Za-z]{3,9}\s+\d{1,2},?\s+\d{2,4}                   # Mar 12 2024
      | \d{4}-\d{2}-\d{2}                                     # 2024-03-12
    )\b""",
    re.VERBOSE,
)

_AMOUNT_RE = re.compile(r"""
    (?P<neg>-|\()?                                # leading minus or (
    (?P<num>\d{1,3}(?:[,\s]\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)
    \)?                                           # closing )
    (?P<dr>\s*(?:CR|DR|Cr|Dr))?                   # optional CR/DR marker
""", re.VERBOSE)


def _to_decimal(raw: str) -> Decimal | None:
    cleaned = raw.replace(",", "").replace(" ", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_date(raw: str) -> date | None:
    try:
        return date_parser.parse(raw, dayfirst=True, fuzzy=True).date()
    except (ValueError, OverflowError):
        return None


# --- decryption ----------------------------------------------------------------------------------

def _decrypt_if_needed(pdf_bytes: bytes, password: str | None) -> bytes:
    """Return decrypted PDF bytes. Raises PDFPasswordRequired on bad/missing password."""
    try:
        with pikepdf.open(io.BytesIO(pdf_bytes), password=password or "") as pdf:
            if password:
                out = io.BytesIO()
                pdf.save(out)
                return out.getvalue()
            return pdf_bytes
    except pikepdf.PasswordError as e:
        raise PDFPasswordRequired("PDF is password protected or password is incorrect") from e


# --- table-based extraction ----------------------------------------------------------------------

_HEADER_HINTS = {
    "date": {"date", "txn date", "transaction date", "value date", "posting date"},
    "description": {
        "description", "narration", "particulars", "details", "transaction remarks", "remarks",
    },
    "debit": {"debit", "withdrawal", "withdrawals", "dr", "debit (inr)", "amount debited"},
    "credit": {"credit", "deposit", "deposits", "cr", "credit (inr)", "amount credited"},
    "amount": {"amount", "amount (inr)", "value"},
}


def _match_header(cell: str | None) -> str | None:
    if not cell:
        return None
    k = cell.strip().lower()
    for col, hints in _HEADER_HINTS.items():
        if k in hints:
            return col
    return None


def _rows_from_tables(pdf: pdfplumber.PDF) -> list[ParsedTransaction]:
    out: list[ParsedTransaction] = []
    for page in pdf.pages:
        try:
            tables = page.extract_tables() or []
        except Exception as e:  # pdfplumber occasionally raises on malformed tables
            logger.debug("extract_tables failed on page %s: %s", page.page_number, e)
            continue
        for table in tables:
            if not table or len(table) < 2:
                continue
            header_idx = None
            header_map: dict[int, str] = {}
            for i, row in enumerate(table[:3]):
                mapped = {j: _match_header(c) for j, c in enumerate(row)}
                found = {v: j for j, v in mapped.items() if v}
                if "date" in found and ("description" in found or "narration" in " ".join(
                    (c or "").lower() for c in row
                )):
                    header_idx = i
                    header_map = {j: v for j, v in mapped.items() if v}
                    break
            if header_idx is None:
                continue
            for row in table[header_idx + 1 :]:
                parsed = _parse_table_row(row, header_map)
                if parsed:
                    out.append(parsed)
    return out


def _parse_table_row(row: list[str | None], header_map: dict[int, str]) -> ParsedTransaction | None:
    get = lambda col: next(  # noqa: E731
        ((row[i] or "").strip() for i, c in header_map.items() if c == col),
        "",
    )
    d_raw = get("date")
    desc = get("description") or " ".join(
        (row[i] or "").strip() for i in range(len(row)) if header_map.get(i) != "date"
    )
    if not d_raw:
        return None
    d = _parse_date(d_raw)
    if not d:
        return None

    debit = Decimal("0")
    credit = Decimal("0")

    debit_raw = get("debit")
    credit_raw = get("credit")
    amount_raw = get("amount")

    if debit_raw:
        v = _to_decimal(debit_raw)
        if v is not None:
            debit = v.copy_abs()
    if credit_raw:
        v = _to_decimal(credit_raw)
        if v is not None:
            credit = v.copy_abs()

    if debit == 0 and credit == 0 and amount_raw:
        # e.g. "1,234.56 DR" or "(1,234.56)" or "-1,234.56"
        m = _AMOUNT_RE.search(amount_raw)
        if m:
            v = _to_decimal(m.group("num"))
            if v is not None:
                is_debit = bool(m.group("neg")) or (m.group("dr") or "").strip().upper() == "DR"
                if is_debit:
                    debit = v.copy_abs()
                else:
                    credit = v.copy_abs()

    if debit == 0 and credit == 0:
        return None

    return ParsedTransaction(
        txn_date=d,
        description=re.sub(r"\s+", " ", desc).strip()[:1024],
        debit=debit,
        credit=credit,
    )


# --- text-based fallback -------------------------------------------------------------------------

_TXN_LINE_RE = re.compile(
    r"""^(?P<date>\S+\s?\S*?\s?\S*?)\s{2,}(?P<rest>.+?)\s{2,}(?P<amount>[-(]?\d[\d,]*(?:\.\d{1,2})?\)?\s*(?:CR|DR|Cr|Dr)?)\s*$""",
)


def _rows_from_text(pdf: pdfplumber.PDF) -> list[ParsedTransaction]:
    out: list[ParsedTransaction] = []
    for page in pdf.pages:
        text = page.extract_text() or ""
        current: ParsedTransaction | None = None
        for raw_line in text.splitlines():
            line = raw_line.rstrip()
            if not line.strip():
                continue
            dmatch = _DATE_RE.match(line.strip())
            if dmatch:
                d = _parse_date(dmatch.group(1))
                if d:
                    # Try to find a trailing amount on this line
                    amts = list(_AMOUNT_RE.finditer(line))
                    if amts:
                        last = amts[-1]
                        v = _to_decimal(last.group("num"))
                        if v is not None:
                            dr_marker = (last.group("dr") or "").strip().upper()
                            if dr_marker == "CR":
                                is_debit = False
                            elif dr_marker == "DR":
                                is_debit = True
                            else:
                                # no explicit marker: bracketed/negative → debit, else default to debit
                                is_debit = True
                            desc = line[dmatch.end() : last.start()].strip(" \t-|:")
                            if current:
                                out.append(current)
                            current = ParsedTransaction(
                                txn_date=d,
                                description=re.sub(r"\s+", " ", desc)[:1024],
                                debit=v.copy_abs() if is_debit else Decimal("0"),
                                credit=Decimal("0") if is_debit else v.copy_abs(),
                            )
                            continue
            # continuation line for current txn's description
            if current and line.strip():
                current.description = re.sub(
                    r"\s+", " ", f"{current.description} {line.strip()}"
                )[:1024]
        if current:
            out.append(current)
    return out


# --- public API ----------------------------------------------------------------------------------

def extract_transactions(pdf_bytes: bytes, password: str | None = None) -> list[ParsedTransaction]:
    decrypted = _decrypt_if_needed(pdf_bytes, password)

    results: list[ParsedTransaction] = []
    with pdfplumber.open(io.BytesIO(decrypted)) as pdf:
        results = _rows_from_tables(pdf)
        if not results:
            logger.info("no rows from tables; falling back to text parsing")
            results = _rows_from_text(pdf)

    # Deduplicate + sort
    seen: set[tuple] = set()
    unique: list[ParsedTransaction] = []
    for t in results:
        key = (t.txn_date, t.description.lower(), t.debit, t.credit)
        if key in seen:
            continue
        seen.add(key)
        unique.append(t)
    unique.sort(key=lambda t: t.txn_date)
    logger.info("extracted %d transactions", len(unique))
    return unique
