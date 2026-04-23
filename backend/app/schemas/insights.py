from decimal import Decimal

from pydantic import BaseModel


class CategoryTotal(BaseModel):
    category: str
    total: Decimal
    count: int


class MonthlyTotal(BaseModel):
    month: str  # YYYY-MM
    debit: Decimal
    credit: Decimal


class RecurringExpense(BaseModel):
    description: str
    category: str
    avg_amount: Decimal
    occurrences: int


class InsightsOut(BaseModel):
    total_debit: Decimal
    total_credit: Decimal
    net: Decimal
    top_categories: list[CategoryTotal]
    monthly: list[MonthlyTotal]
    recurring: list[RecurringExpense]
    suggestions: list[str]
    summary: str


class ChatIn(BaseModel):
    message: str


class ChatOut(BaseModel):
    reply: str
