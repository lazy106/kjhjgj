import json
from collections import defaultdict

from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Transaction
from app.utils.logger import logger

settings = get_settings()


def generate_insights(db: Session, user_id: str) -> dict:
    """Generate financial insights from user's transactions."""
    transactions = db.query(Transaction).filter(Transaction.user_id == user_id).all()

    if not transactions:
        return {
            "total_spent": 0,
            "total_credited": 0,
            "category_breakdown": {},
            "top_spending_category": "N/A",
            "monthly_trends": {},
            "saving_suggestions": ["Upload a bank statement to get started!"],
            "recurring_expenses": [],
        }

    total_spent = sum(t.debit or 0 for t in transactions)
    total_credited = sum(t.credit or 0 for t in transactions)

    category_breakdown: dict[str, float] = defaultdict(float)
    for t in transactions:
        if t.debit and t.debit > 0:
            category_breakdown[t.category or "Uncategorized"] += t.debit

    top_spending_category = max(category_breakdown, key=category_breakdown.get) if category_breakdown else "N/A"

    monthly_trends: dict[str, dict[str, float]] = defaultdict(lambda: {"debit": 0.0, "credit": 0.0})
    for t in transactions:
        month_key = t.transaction_date.strftime("%Y-%m")
        monthly_trends[month_key]["debit"] += t.debit or 0
        monthly_trends[month_key]["credit"] += t.credit or 0

    recurring = _detect_recurring_expenses(transactions)
    suggestions = _generate_saving_suggestions(category_breakdown, total_spent, total_credited, recurring)

    return {
        "total_spent": round(total_spent, 2),
        "total_credited": round(total_credited, 2),
        "category_breakdown": {k: round(v, 2) for k, v in dict(category_breakdown).items()},
        "top_spending_category": top_spending_category,
        "monthly_trends": {k: {mk: round(mv, 2) for mk, mv in v.items()} for k, v in dict(monthly_trends).items()},
        "saving_suggestions": suggestions,
        "recurring_expenses": recurring,
    }


def _detect_recurring_expenses(transactions: list[Transaction]) -> list[dict]:
    """Detect recurring expenses based on similar descriptions and amounts."""
    expense_map: dict[str, list] = defaultdict(list)

    for t in transactions:
        if t.debit and t.debit > 0:
            key = (t.description.lower().strip()[:30], round(t.debit, 0))
            expense_map[str(key)].append({
                "description": t.description,
                "amount": t.debit,
                "date": t.transaction_date.isoformat(),
            })

    recurring = []
    for _key, occurrences in expense_map.items():
        if len(occurrences) >= 2:
            recurring.append({
                "description": occurrences[0]["description"],
                "amount": occurrences[0]["amount"],
                "frequency": len(occurrences),
                "dates": [o["date"] for o in occurrences],
            })

    return recurring


def _generate_saving_suggestions(
    category_breakdown: dict[str, float],
    total_spent: float,
    total_credited: float,
    recurring: list[dict],
) -> list[str]:
    """Generate saving suggestions based on spending patterns."""
    suggestions = []

    if total_spent > total_credited * 0.9:
        suggestions.append(
            "Your spending is over 90% of your income. Consider creating a stricter budget."
        )

    if "Food & Dining" in category_breakdown:
        food_pct = (category_breakdown["Food & Dining"] / total_spent * 100) if total_spent > 0 else 0
        if food_pct > 25:
            suggestions.append(
                f"Food & Dining is {food_pct:.0f}% of spending. Try meal prepping to reduce costs."
            )

    if "Entertainment" in category_breakdown:
        ent_pct = (category_breakdown["Entertainment"] / total_spent * 100) if total_spent > 0 else 0
        if ent_pct > 15:
            suggestions.append(
                f"Entertainment spending is {ent_pct:.0f}% of total. Look for free alternatives."
            )

    if "Shopping" in category_breakdown:
        shop_pct = (category_breakdown["Shopping"] / total_spent * 100) if total_spent > 0 else 0
        if shop_pct > 20:
            suggestions.append(
                "Shopping is a big expense. Try a 24-hour rule before impulse purchases."
            )

    subscription_total = sum(r["amount"] * r["frequency"] for r in recurring)
    if subscription_total > 0:
        suggestions.append(
            f"You have {len(recurring)} recurring expenses totaling ${subscription_total:.2f}. Review and cancel unused subscriptions."
        )

    if not suggestions:
        suggestions.append("Your spending looks balanced! Keep up the good financial habits.")

    return suggestions


def chat_about_spending(db: Session, user_id: str, message: str) -> str:
    """Chat about spending using AI or rule-based responses."""
    transactions = db.query(Transaction).filter(Transaction.user_id == user_id).all()

    if not transactions:
        return "You haven't uploaded any bank statements yet. Upload one to start tracking your expenses!"

    total_spent = sum(t.debit or 0 for t in transactions)
    total_credited = sum(t.credit or 0 for t in transactions)
    category_breakdown: dict[str, float] = defaultdict(float)
    for t in transactions:
        if t.debit and t.debit > 0:
            category_breakdown[t.category or "Uncategorized"] += t.debit

    context = f"""User's financial data:
- Total spent: ${total_spent:.2f}
- Total credited: ${total_credited:.2f}
- Number of transactions: {len(transactions)}
- Category breakdown: {json.dumps({k: round(v, 2) for k, v in category_breakdown.items()})}
- Recent transactions: {json.dumps([{"desc": t.description, "debit": t.debit, "credit": t.credit, "date": t.transaction_date.isoformat(), "category": t.category} for t in transactions[-10:]])}"""

    if settings.OPENAI_API_KEY:
        try:
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a helpful financial assistant. Answer questions about the user's spending based on their data.\n\n{context}",
                    },
                    {"role": "user", "content": message},
                ],
                temperature=0.7,
                max_tokens=500,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"LLM chat failed: {e}")

    return _rule_based_chat(message, total_spent, total_credited, category_breakdown, transactions)


def _rule_based_chat(
    message: str,
    total_spent: float,
    total_credited: float,
    category_breakdown: dict[str, float],
    transactions: list,
) -> str:
    """Provide rule-based responses when LLM is not available."""
    msg_lower = message.lower()

    if any(kw in msg_lower for kw in ["total", "how much", "spent", "spending"]):
        return f"Your total spending is ${total_spent:.2f} across {len(transactions)} transactions."

    if any(kw in msg_lower for kw in ["income", "earn", "credit", "salary"]):
        return f"Your total income/credits amount to ${total_credited:.2f}."

    if any(kw in msg_lower for kw in ["category", "breakdown", "where"]):
        breakdown = "\n".join(f"  - {k}: ${v:.2f}" for k, v in sorted(category_breakdown.items(), key=lambda x: -x[1]))
        return f"Here's your spending by category:\n{breakdown}"

    if any(kw in msg_lower for kw in ["save", "saving", "reduce", "cut"]):
        top_cat = max(category_breakdown, key=category_breakdown.get) if category_breakdown else "N/A"
        return f"Your highest spending category is {top_cat} (${category_breakdown.get(top_cat, 0):.2f}). Consider reducing spending there first."

    return f"You have {len(transactions)} transactions. Total spent: ${total_spent:.2f}, Total credited: ${total_credited:.2f}. Ask me about specific categories or spending patterns!"
