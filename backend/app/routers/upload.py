import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models import User, Upload, Transaction
from app.schemas import UploadResponse
from app.services.pdf_parser import extract_transactions_from_pdf
from app.services.categorizer import categorize_transactions
from app.utils.logger import logger

settings = get_settings()
router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    password: str = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(settings.UPLOAD_DIR, f"{uuid.uuid4()}_{file.filename}")

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        logger.info(f"Processing PDF: {file.filename} for user {current_user.id}")

        raw_transactions = extract_transactions_from_pdf(file_path, password)
        categorized = categorize_transactions(raw_transactions)

        upload = Upload(
            user_id=current_user.id,
            filename=file.filename,
            transaction_count=len(categorized),
        )
        db.add(upload)
        db.flush()

        for txn in categorized:
            transaction = Transaction(
                user_id=current_user.id,
                upload_id=upload.id,
                transaction_date=txn["transaction_date"],
                description=txn["description"],
                debit=txn.get("debit", 0),
                credit=txn.get("credit", 0),
                category=txn.get("category", "Uncategorized"),
            )
            db.add(transaction)

        db.commit()
        db.refresh(upload)

        logger.info(f"Successfully processed {len(categorized)} transactions from {file.filename}")
        return upload

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to process PDF")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
