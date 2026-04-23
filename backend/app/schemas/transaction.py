from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class TransactionOut(BaseModel):
    id: int
    txn_date: date
    description: str
    debit: Decimal
    credit: Decimal
    category: str
    notes: str | None = None
    upload_id: int | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class TransactionUpdateIn(BaseModel):
    category: str | None = Field(default=None, max_length=64)
    description: str | None = Field(default=None, max_length=1024)
    notes: str | None = Field(default=None, max_length=1024)


class UploadOut(BaseModel):
    upload_id: int
    filename: str
    num_transactions: int
    preview: list[TransactionOut]
