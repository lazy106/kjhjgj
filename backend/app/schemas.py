from datetime import date, datetime
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: str | None = None


class TransactionResponse(BaseModel):
    id: str
    transaction_date: date
    description: str
    debit: float | None
    credit: float | None
    category: str | None
    upload_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TransactionUpdate(BaseModel):
    description: str | None = None
    debit: float | None = None
    credit: float | None = None
    category: str | None = None
    transaction_date: date | None = None


class UploadResponse(BaseModel):
    id: str
    filename: str
    uploaded_at: datetime
    status: str
    transaction_count: int

    model_config = {"from_attributes": True}


class InsightsResponse(BaseModel):
    total_spent: float
    total_credited: float
    category_breakdown: dict[str, float]
    top_spending_category: str
    monthly_trends: dict[str, dict[str, float]]
    saving_suggestions: list[str]
    recurring_expenses: list[dict]


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
