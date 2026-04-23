import json

from openai import OpenAI

from app.config import get_settings
from app.utils.logger import logger

settings = get_settings()

CATEGORY_RULES: dict[str, list[str]] = {
    "Food & Dining": [
        "restaurant", "cafe", "coffee", "pizza", "burger", "food", "dining",
        "swiggy", "zomato", "uber eats", "doordash", "grubhub", "mcdonald",
        "starbucks", "subway", "kfc", "dominos", "bakery", "lunch", "dinner",
    ],
    "Groceries": [
        "grocery", "supermarket", "walmart", "target", "costco", "kroger",
        "whole foods", "trader joe", "aldi", "big bazaar", "dmart",
    ],
    "Transportation": [
        "uber", "lyft", "ola", "taxi", "cab", "fuel", "gas station",
        "petrol", "diesel", "parking", "toll", "metro", "bus", "train",
    ],
    "Shopping": [
        "amazon", "flipkart", "ebay", "shopping", "mall", "store",
        "retail", "online", "purchase", "buy",
    ],
    "Bills & Utilities": [
        "electric", "electricity", "water", "gas bill", "internet",
        "broadband", "phone bill", "mobile", "utility", "maintenance",
    ],
    "Entertainment": [
        "netflix", "spotify", "youtube", "movie", "cinema", "theater",
        "hbo", "disney", "prime video", "gaming", "playstation", "xbox",
    ],
    "Healthcare": [
        "hospital", "doctor", "pharmacy", "medical", "health", "clinic",
        "dental", "medicine", "lab test", "diagnostic",
    ],
    "Rent & Housing": [
        "rent", "mortgage", "housing", "lease", "property",
    ],
    "Insurance": [
        "insurance", "premium", "policy", "lic", "life insurance",
    ],
    "Salary & Income": [
        "salary", "payroll", "income", "wages", "bonus", "commission",
        "freelance", "payment received", "credit",
    ],
    "ATM & Cash": [
        "atm", "cash withdrawal", "cash deposit",
    ],
    "Subscriptions": [
        "subscription", "membership", "gym", "club", "annual",
    ],
    "Education": [
        "school", "college", "university", "tuition", "course",
        "udemy", "coursera", "education", "book",
    ],
    "Travel": [
        "hotel", "flight", "airline", "booking", "travel", "trip",
        "airbnb", "makemytrip", "expedia",
    ],
    "Transfer": [
        "transfer", "neft", "rtgs", "imps", "upi", "bank transfer",
    ],
}


def categorize_by_rules(description: str) -> str:
    """Categorize a transaction using keyword rules."""
    desc_lower = description.lower()
    for category, keywords in CATEGORY_RULES.items():
        for keyword in keywords:
            if keyword in desc_lower:
                return category
    return "Uncategorized"


def categorize_with_llm(descriptions: list[str]) -> dict[str, str]:
    """Categorize transactions using OpenAI LLM."""
    if not settings.OPENAI_API_KEY:
        return {desc: categorize_by_rules(desc) for desc in descriptions}

    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        prompt = f"""Categorize each transaction description into one of these categories:
Food & Dining, Groceries, Transportation, Shopping, Bills & Utilities,
Entertainment, Healthcare, Rent & Housing, Insurance, Salary & Income,
ATM & Cash, Subscriptions, Education, Travel, Transfer, Uncategorized.

Return a JSON object mapping each description to its category.

Descriptions:
{json.dumps(descriptions)}"""

        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0,
        )

        result = json.loads(response.choices[0].message.content)
        return result
    except Exception as e:
        logger.warning(f"LLM categorization failed, falling back to rules: {e}")
        return {desc: categorize_by_rules(desc) for desc in descriptions}


def categorize_transactions(transactions: list[dict]) -> list[dict]:
    """Categorize a list of transactions using LLM with fallback to rules."""
    descriptions = [t["description"] for t in transactions]

    if settings.OPENAI_API_KEY:
        category_map = categorize_with_llm(descriptions)
    else:
        category_map = {desc: categorize_by_rules(desc) for desc in descriptions}

    for txn in transactions:
        category = category_map.get(txn["description"], "Uncategorized")
        if category == "Uncategorized":
            category = categorize_by_rules(txn["description"])
        txn["category"] = category

    return transactions
