from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.core.database import DatabaseAdapter, get_db

router = APIRouter()


@router.get("")
def list_logs(current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    logs = db.find("audit_logs")
    # Sort logs by created_at or id descending
    logs.sort(key=lambda item: item.get("id", 0), reverse=True)
    return logs
