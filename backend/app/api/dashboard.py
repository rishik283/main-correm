from datetime import datetime
from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.core.database import DatabaseAdapter, get_db

router = APIRouter()


@router.get("")
def dashboard(current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    documents = db.find("documents")
    
    # Calculate daily and monthly uploads
    daily_uploads = {}
    monthly_uploads = {}
    
    for doc in documents:
        # created_at can be a datetime object or a string depending on DB backend
        dt = doc.get("created_at")
        if not dt:
            continue
        
        # If it's a string, try parsing it
        if isinstance(dt, str):
            try:
                # ISO format like "2026-08-03T11:00:55..."
                parsed_dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
            except Exception:
                try:
                    parsed_dt = datetime.strptime(dt[:10], "%Y-%m-%d")
                except Exception:
                    parsed_dt = datetime.utcnow()
        else:
            parsed_dt = dt
            
        day_str = parsed_dt.strftime("%Y-%m-%d")
        month_str = parsed_dt.strftime("%Y-%m")
        
        daily_uploads[day_str] = daily_uploads.get(day_str, 0) + 1
        monthly_uploads[month_str] = monthly_uploads.get(month_str, 0) + 1

    # Sort recent uploads
    recent_activity = []
    sorted_docs = sorted(documents, key=lambda x: x.get("id", 0), reverse=True)
    
    # Get last 5 audit logs as well to get accurate activity stream
    audit_logs = db.find("audit_logs")
    sorted_logs = sorted(audit_logs, key=lambda x: x.get("id", 0), reverse=True)[:6]
    
    recent_activity = [
        {
            "id": log.get("id"),
            "document_id": log.get("document_id"),
            "action": log.get("action"),
            "status": log.get("status"),
            "remarks": log.get("remarks"),
            "created_at": log.get("created_at")
        }
        for log in sorted_logs
    ]

    total_docs = len(documents)
    parsed_docs = sum(1 for d in documents if d.get("status") in {"Parsed", "Approved", "Review Pending"})
    failed_docs = sum(1 for d in documents if d.get("status") in {"Validation Failed", "Rejected"})
    
    success_rate = round((parsed_docs / total_docs * 100) if total_docs else 0, 2)
    avg_processing = round(sum(d.get("processing_time", 0.0) for d in documents) / total_docs, 2) if total_docs else 0.0

    # Get documents by type
    docs_by_type = {}
    for d in documents:
        t = d.get("document_type", "Unknown")
        docs_by_type[t] = docs_by_type.get(t, 0) + 1

    return {
        "total_documents": total_docs,
        "successfully_parsed": parsed_docs,
        "failed_parsing": failed_docs,
        "success_rate": success_rate,
        "average_processing_time": avg_processing,
        "documents_by_type": docs_by_type,
        "daily_uploads": daily_uploads,
        "monthly_uploads": monthly_uploads,
        "recent_activity": recent_activity,
    }
