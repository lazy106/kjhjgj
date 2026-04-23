import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db import get_db
from app.models.transaction import Transaction
from app.models.upload import Upload
from app.models.user import User
from app.schemas.transaction import TransactionOut, UploadOut
from app.services.categorizer import categorize_batch
from app.services.pdf_extractor import PDFPasswordRequired, extract_transactions

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/upload", response_model=UploadOut)
async def upload_pdf(
    file: UploadFile = File(...),
    password: str | None = Form(default=None),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> UploadOut:
    settings = get_settings()
    if file.content_type not in {"application/pdf", "application/x-pdf", "application/octet-stream"}:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")

    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413, detail=f"File exceeds max size of {settings.max_upload_mb} MB"
        )

    try:
        parsed = extract_transactions(data, password=password)
    except PDFPasswordRequired as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "password_required", "message": str(e)},
        )
    except Exception as e:  # noqa: BLE001
        logger.exception("PDF parse failed")
        raise HTTPException(status_code=422, detail=f"Could not parse PDF: {e}")

    if not parsed:
        raise HTTPException(
            status_code=422,
            detail="No transactions could be extracted. Is this a supported bank statement?",
        )

    categories = categorize_batch([t.description for t in parsed])

    upload = Upload(
        user_id=current.id,
        filename=file.filename or "statement.pdf",
        num_transactions=len(parsed),
        status="completed",
    )
    db.add(upload)
    db.flush()

    models = [
        Transaction(
            user_id=current.id,
            upload_id=upload.id,
            txn_date=t.txn_date,
            description=t.description,
            debit=t.debit,
            credit=t.credit,
            category=categories[i] if i < len(categories) else "Other",
        )
        for i, t in enumerate(parsed)
    ]
    db.add_all(models)
    db.commit()
    for m in models:
        db.refresh(m)

    return UploadOut(
        upload_id=upload.id,
        filename=upload.filename,
        num_transactions=len(models),
        preview=[TransactionOut.model_validate(m) for m in models[:25]],
    )
