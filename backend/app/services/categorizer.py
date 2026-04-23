"""Transaction categorization.

Tries an LLM if OPENAI_API_KEY is set; otherwise uses a deterministic keyword ruleset.
Returns a list of category strings (one per input transaction).
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Sequence

from app.core.config import get_settings
from app.services.llm_client import LLMClient

logger = logging.getLogger(__name__)


CATEGORIES: list[str] = [
    "Food & Dining",
    "Groceries",
    "Transport",
    "Travel",
    "Shopping",
    "Entertainment",
    "Utilities",
    "Rent & Housing",
    "Health",
    "Education",
    "Subscriptions",
    "Transfers",
    "Salary",
    "Investments",
    "Fees & Charges",
    "Cash",
    "Other",
]


RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(uber|ola|lyft|rapido|metro|irctc|railway|bus|taxi|cab|fuel|petrol|diesel|shell|indian oil)\b", re.I), "Transport"),
    (re.compile(r"\b(swiggy|zomato|dominos|mcdonald|kfc|starbucks|cafe|restaurant|dineout|doordash|ubereats)\b", re.I), "Food & Dining"),
    (re.compile(r"\b(amazon|flipkart|myntra|ajio|walmart|target|ebay|aliexpress|shop|store)\b", re.I), "Shopping"),
    (re.compile(r"\b(bigbasket|grofers|blinkit|dunzo|instamart|tesco|costco|whole foods|kroger|safeway)\b", re.I), "Groceries"),
    (re.compile(r"\b(netflix|spotify|prime video|hotstar|disney|youtube|apple music|icloud|google one|onedrive|dropbox)\b", re.I), "Subscriptions"),
    (re.compile(r"\b(electricity|bses|tata power|reliance energy|gas|piped|bsnl|airtel|jio|vi |vodafone|mtnl|comcast|verizon|at&t|broadband|wifi|internet|water bill)\b", re.I), "Utilities"),
    (re.compile(r"\b(rent|landlord|housing|apartment|lease|maintenance)\b", re.I), "Rent & Housing"),
    (re.compile(r"\b(pharm|apollo|medplus|clinic|hospital|doctor|medical|cvs|walgreens)\b", re.I), "Health"),
    (re.compile(r"\b(airbnb|hotel|flight|airline|indigo|spicejet|vistara|delta|american airlines|emirates|booking\.com|makemytrip|yatra|expedia|goibibo)\b", re.I), "Travel"),
    (re.compile(r"\b(movie|pvr|inox|bookmyshow|cinema|theater|concert|ticketmaster)\b", re.I), "Entertainment"),
    (re.compile(r"\b(college|university|coursera|udemy|byju|tuition|school|edx|pluralsight)\b", re.I), "Education"),
    (re.compile(r"\b(salary|payroll|stipend)\b", re.I), "Salary"),
    (re.compile(r"\b(mutual fund|sip|zerodha|groww|robinhood|etrade|coinbase|crypto|stocks|dividend)\b", re.I), "Investments"),
    (re.compile(r"\b(atm|cash withdrawal|cwdr)\b", re.I), "Cash"),
    (re.compile(r"\b(fee|charge|gst|service charge|annual fee|late fee|penalty|finance charge|interest)\b", re.I), "Fees & Charges"),
    (re.compile(r"\b(neft|imps|upi|rtgs|transfer|trf|wire|zelle|venmo|paypal)\b", re.I), "Transfers"),
]


def categorize_by_rules(description: str) -> str:
    for pattern, cat in RULES:
        if pattern.search(description or ""):
            return cat
    return "Other"


def categorize_batch(descriptions: Sequence[str]) -> list[str]:
    """Categorize a batch of descriptions using the LLM if available, else rules."""
    settings = get_settings()
    if not settings.llm_enabled or not descriptions:
        return [categorize_by_rules(d) for d in descriptions]

    client = LLMClient()
    system = (
        "You are a financial assistant. Assign each transaction description to exactly one "
        f"category from this list: {', '.join(CATEGORIES)}. "
        "Respond with a JSON object {\"categories\": [..]} where the array has the same length "
        "and order as the input list. Use 'Other' if unsure."
    )
    user = json.dumps({"transactions": list(descriptions)}, ensure_ascii=False)
    try:
        text = client.json_completion(system=system, user=user)
        data = json.loads(text)
        cats = data.get("categories") or []
        if len(cats) == len(descriptions):
            return [c if c in CATEGORIES else "Other" for c in cats]
        logger.warning("LLM returned %d categories for %d inputs; falling back to rules",
                       len(cats), len(descriptions))
    except Exception as e:  # noqa: BLE001
        logger.warning("LLM categorization failed (%s); using rules", e)
    return [categorize_by_rules(d) for d in descriptions]
