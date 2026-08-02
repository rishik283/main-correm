from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.core.database import DatabaseAdapter, get_db

router = APIRouter()


@router.get("")
def dashboard(current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    documents = db.find("documents")
    return {
        "total_documents": len(documents),
        "successfully_parsed": sum(1 for d in documents if d.get("status") == "Parsed"),
        "failed_parsing": sum(1 for d in documents if d.get("status") in {"Validation Failed", "Rejected"}),
        "success_rate": round((sum(1 for d in documents if d.get("status") == "Parsed") / len(documents) * 100) if documents else 0, 2),
        "average_processing_time": round(sum(d.get("processing_time", 0.0) for d in documents) / len(documents), 2) if documents else 0,
        "documents_by_type": {
            document_type: sum(1 for d in documents if d.get("document_type") == document_type) for document_type in {d.get("document_type") for d in documents}
        },
        "recent_activity": [
            {"document_name": doc["document_name"], "status": doc.get("status"), "uploaded_by": doc.get("uploaded_by")}
            for doc in sorted(documents, key=lambda x: x.get("id", 0), reverse=True)[:5]
        ],
    }
