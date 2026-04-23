import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionOut, TransactionUpdateIn

router = APIRouter()


def _base_query(user_id: int, category: str | None, start: date | None, end: date | None):
    stmt = select(Transaction).where(Transaction.user_id == user_id)
    if category:
        stmt = stmt.where(Transaction.category == category)
    if start:
        stmt = stmt.where(Transaction.txn_date >= start)
    if end:
        stmt = stmt.where(Transaction.txn_date <= end)
    return stmt.order_by(Transaction.txn_date.desc(), Transaction.id.desc())


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    category: str | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    limit: int = Query(default=500, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> list[TransactionOut]:
    stmt = _base_query(current.id, category, start, end).limit(limit).offset(offset)
    rows = db.execute(stmt).scalars().all()
    return [TransactionOut.model_validate(r) for r in rows]


@router.patch("/transactions/{txn_id}", response_model=TransactionOut)
def update_transaction(
    txn_id: int,
    payload: TransactionUpdateIn,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> TransactionOut:
    txn = db.get(Transaction, txn_id)
    if not txn or txn.user_id != current.id:
        raise HTTPException(status_code=404, detail="Transaction not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(txn, k, v)
    db.commit()
    db.refresh(txn)
    return TransactionOut.model_validate(txn)


# Kept for compatibility with the spec ("/update" endpoint)
@router.patch("/update/{txn_id}", response_model=TransactionOut, include_in_schema=False)
def update_transaction_alias(
    txn_id: int,
    payload: TransactionUpdateIn,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> TransactionOut:
    return update_transaction(txn_id, payload, db, current)


@router.get("/transactions/export.csv")
def export_csv(
    category: str | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> StreamingResponse:
    stmt = _base_query(current.id, category, start, end)
    rows = db.execute(stmt).scalars().all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["date", "description", "debit", "credit", "category", "notes"])
    for r in rows:
        writer.writerow(
            [
                r.txn_date.isoformat(),
                r.description,
                f"{r.debit:.2f}",
                f"{r.credit:.2f}",
                r.category,
                r.notes or "",
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"},
    )
