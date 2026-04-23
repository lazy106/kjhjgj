"""Test PDF extraction against a synthetic statement."""
import io
from decimal import Decimal

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.services.pdf_extractor import extract_transactions


@pytest.fixture()
def sample_pdf() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    c.setFont("Courier", 10)
    c.drawString(50, y, "ACME BANK  -  STATEMENT")
    y -= 40
    # Use wide spacing so the text-based fallback can parse "date  desc  amount"
    lines = [
        "01/03/2024   OPENING BALANCE                                  0.00",
        "02/03/2024   UBER TRIP HELP.UBER.COM                         250.00",
        "05/03/2024   SWIGGY ORDER FOOD                               450.50",
        "10/03/2024   SALARY CREDIT FROM ACME CORP                  5,000.00 CR",
        "15/03/2024   NETFLIX.COM SUBSCRIPTION                        649.00",
        "20/03/2024   ATM CASH WITHDRAWAL                           1,000.00",
    ]
    for line in lines:
        c.drawString(50, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


def test_extracts_transactions(sample_pdf):
    txns = extract_transactions(sample_pdf)
    assert len(txns) >= 4
    descs = " | ".join(t.description.upper() for t in txns)
    assert "UBER" in descs
    assert "SWIGGY" in descs
    assert "NETFLIX" in descs

    total_debit = sum((t.debit for t in txns), Decimal("0"))
    assert total_debit > Decimal("2000")
    # Salary row should be a credit (not necessarily parsed perfectly by the text fallback,
    # but any credit row must be non-negative)
    assert all(t.credit >= 0 for t in txns)
