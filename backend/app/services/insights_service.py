"""Compute insights (aggregates + recurring + LLM suggestions) from a user's transactions."""

from __future__ import annotations

import json
import logging
import re
from collections import Counter, defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.transaction import Transaction
from app.schemas.insights import (
    CategoryTotal,
    InsightsOut,
    MonthlyTotal,
    RecurringExpense,
)
from app.services.llm_client import LLMClient

logger = logging.getLogger(__name__)


def _normalize_merchant(desc: str) -> str:
    """Strip numbers / ids so repeated vendor names collapse together."""
    s = re.sub(r"[^A-Za-z ]+", " ", desc or "").strip().lower()
    s = re.sub(r"\s+", " ", s)
    # take first 3 significant words
    return " ".join(s.split()[:3])


def compute_insights(db: Session, user_id: int) -> InsightsOut:
    rows = db.execute(
        select(Transaction).where(Transaction.user_id == user_id)
    ).scalars().all()

    total_debit = sum((t.debit for t in rows), Decimal("0"))
    total_credit = sum((t.credit for t in rows), Decimal("0"))

    cat_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    cat_counts: Counter[str] = Counter()
    for t in rows:
        if t.debit and t.debit > 0:
            cat_totals[t.category] += t.debit
            cat_counts[t.category] += 1

    top_categories = [
        CategoryTotal(category=c, total=v, count=cat_counts[c])
        for c, v in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)
    ][:8]

    monthly_map: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"debit": Decimal("0"), "credit": Decimal("0")}
    )
    for t in rows:
        m = t.txn_date.strftime("%Y-%m")
        monthly_map[m]["debit"] += t.debit
        monthly_map[m]["credit"] += t.credit
    monthly = [
        MonthlyTotal(month=m, debit=v["debit"], credit=v["credit"])
        for m, v in sorted(monthly_map.items())
    ]

    # recurring: same normalized merchant appearing in >=3 months with similar debit amount
    by_merchant: dict[str, list[Transaction]] = defaultdict(list)
    for t in rows:
        if t.debit and t.debit > 0:
            by_merchant[_normalize_merchant(t.description)].append(t)

    recurring: list[RecurringExpense] = []
    for merchant, txns in by_merchant.items():
        months = {t.txn_date.strftime("%Y-%m") for t in txns}
        if len(months) >= 3 and merchant:
            avg = sum((t.debit for t in txns), Decimal("0")) / Decimal(len(txns))
            recurring.append(
                RecurringExpense(
                    description=merchant.title(),
                    category=Counter([t.category for t in txns]).most_common(1)[0][0],
                    avg_amount=avg.quantize(Decimal("0.01")),
                    occurrences=len(txns),
                )
            )
    recurring.sort(key=lambda r: (r.occurrences, r.avg_amount), reverse=True)
    recurring = recurring[:10]

    summary, suggestions = _summary_and_suggestions(
        total_debit=total_debit,
        total_credit=total_credit,
        top_categories=top_categories,
        recurring=recurring,
    )

    return InsightsOut(
        total_debit=total_debit,
        total_credit=total_credit,
        net=total_credit - total_debit,
        top_categories=top_categories,
        monthly=monthly,
        recurring=recurring,
        suggestions=suggestions,
        summary=summary,
    )


def _summary_and_suggestions(
    total_debit: Decimal,
    total_credit: Decimal,
    top_categories: list[CategoryTotal],
    recurring: list[RecurringExpense],
) -> tuple[str, list[str]]:
    if get_settings().llm_enabled:
        try:
            client = LLMClient()
            payload = {
                "total_debit": float(total_debit),
                "total_credit": float(total_credit),
                "top_categories": [c.model_dump(mode="json") for c in top_categories],
                "recurring": [r.model_dump(mode="json") for r in recurring],
            }
            system = (
                "You are a friendly personal finance coach. Given aggregate spending data, "
                "produce a concise 2-3 sentence summary and 3-6 actionable savings suggestions. "
                "Return JSON {\"summary\": str, \"suggestions\": [str]}. Suggestions must be "
                "specific, reference actual categories/merchants when possible, and be non-judgmental."
            )
            text = client.json_completion(system=system, user=json.dumps(payload))
            data = json.loads(text)
            summary = str(data.get("summary") or "").strip() or _fallback_summary(
                total_debit, total_credit, top_categories
            )
            suggestions = [str(s) for s in (data.get("suggestions") or [])][:6]
            if not suggestions:
                suggestions = _fallback_suggestions(top_categories, recurring)
            return summary, suggestions
        except Exception as e:  # noqa: BLE001
            logger.warning("LLM insights failed (%s); using fallback", e)

    return (
        _fallback_summary(total_debit, total_credit, top_categories),
        _fallback_suggestions(top_categories, recurring),
    )


def _fallback_summary(
    total_debit: Decimal, total_credit: Decimal, top: list[CategoryTotal]
) -> str:
    net = total_credit - total_debit
    top_txt = top[0].category if top else "miscellaneous"
    direction = "saved" if net >= 0 else "overspent"
    return (
        f"You {direction} {abs(net):,.2f} across your statements. "
        f"Your largest spending category is {top_txt}."
    )


def _fallback_suggestions(
    top: list[CategoryTotal], recurring: list[RecurringExpense]
) -> list[str]:
    out: list[str] = []
    if top:
        out.append(
            f"Consider capping {top[0].category} at 80% of its current level to save "
            f"roughly {(top[0].total * Decimal('0.2')):,.2f}."
        )
    if len(top) >= 2:
        out.append(
            f"Review your second-biggest category ({top[1].category}) — small cuts here compound quickly."
        )
    if recurring:
        names = ", ".join(r.description for r in recurring[:3])
        out.append(f"Audit recurring charges: {names}. Cancel any you no longer use.")
    out.extend(
        [
            "Move surplus into a high-yield savings account on payday, before discretionary spend.",
            "Set a weekly review reminder to re-categorize transactions and spot anomalies early.",
        ]
    )
    return out[:6]


def answer_chat(db: Session, user_id: int, message: str) -> str:
    """Grounded chat: summarize the user's data and let the LLM answer on top of it."""
    insights = compute_insights(db, user_id)
    context = {
        "total_debit": float(insights.total_debit),
        "total_credit": float(insights.total_credit),
        "net": float(insights.net),
        "top_categories": [c.model_dump(mode="json") for c in insights.top_categories],
        "monthly": [m.model_dump(mode="json") for m in insights.monthly[-6:]],
        "recurring": [r.model_dump(mode="json") for r in insights.recurring],
    }
    if get_settings().llm_enabled:
        try:
            client = LLMClient()
            system = (
                "You are a helpful personal-finance assistant. Use ONLY the JSON context below to "
                "answer. If the context doesn't contain the answer, say so. Keep answers under 120 words."
                f"\n\nCONTEXT:\n{json.dumps(context)}"
            )
            return client.chat(system=system, user=message)
        except Exception as e:  # noqa: BLE001
            logger.warning("LLM chat failed (%s); using canned reply", e)

    return (
        f"{insights.summary} "
        f"Your top category is {insights.top_categories[0].category if insights.top_categories else 'n/a'}. "
        "Configure OPENAI_API_KEY for richer conversational answers."
    )
