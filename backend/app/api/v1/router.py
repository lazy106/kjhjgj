from fastapi import APIRouter

from app.api.v1.endpoints import auth, chat, insights, transactions, upload

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(upload.router, tags=["upload"])
api_router.include_router(transactions.router, tags=["transactions"])
api_router.include_router(insights.router, tags=["insights"])
api_router.include_router(chat.router, tags=["chat"])
