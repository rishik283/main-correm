import os
import time
from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.database import DatabaseAdapter, get_db
from app.api.auth import get_current_user
from app.schemas.document import DocumentOut, DocumentUploadResponse
from app.core.config import settings

router = APIRouter()

ALLOWED_TYPES = {"pdf", "jpg", "jpeg", "png"}
MAX_SIZE = 25 * 1024 * 1024


@router.post("/upload", response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: DatabaseAdapter = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    extension = file.filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    file_bytes = file.file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file not allowed")
    if len(file_bytes) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File too large")

    os.makedirs(settings.upload_dir, exist_ok=True)
    file_path = os.path.join(settings.upload_dir, f"{int(time.time())}_{file.filename}")
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    document = {
        "document_name": file.filename,
        "document_type": classify_document(file.filename),
        "file_path": file_path,
        "uploaded_by": current_user["email"],
        "status": "Uploaded",
        "processing_time": 0.0,
        "file_size": len(file_bytes),
    }
    created = db.insert_one("documents", document)
    log_event(db, created["id"], "Document Uploaded", "Completed", "Document uploaded successfully")

    return DocumentUploadResponse(
        id=created["id"],
        document_name=created["document_name"],
        document_type=created["document_type"],
        uploaded_by=created["uploaded_by"],
        status=created["status"],
        processing_time=created["processing_time"],
        file_size=created["file_size"],
    )


@router.get("", response_model=List[DocumentOut])
def list_documents(current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    documents = db.find("documents")
    documents.sort(key=lambda item: item.get("id", 0), reverse=True)
    return [
        DocumentOut(
            id=item["id"],
            document_name=item["document_name"],
            document_type=item["document_type"],
            file_path=item["file_path"],
            uploaded_by=item["uploaded_by"],
            status=item["status"],
            processing_time=item.get("processing_time", 0.0),
            file_size=item.get("file_size", 0.0),
        )
        for item in documents
    ]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    document = db.find_one("documents", {"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentOut(**document)


@router.delete("/{document_id}")
def delete_document(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    document = db.find_one("documents", {"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete_one("documents", {"id": document_id})
    return {"message": "Document deleted"}


def classify_document(filename: str) -> str:
    lowered = filename.lower()
    if "bank" in lowered or "statement" in lowered:
        return "Bank Statement"
    if "invoice" in lowered:
        return "Invoice"
    if "salary" in lowered or "slip" in lowered:
        return "Salary Slip"
    if "gst" in lowered:
        return "GST Return"
    if "itr" in lowered or "income" in lowered:
        return "Income Tax Return"
    if "balance" in lowered:
        return "Balance Sheet"
    if "pnl" in lowered or "profit" in lowered or "loss" in lowered:
        return "Profit & Loss Statement"
    return "Unknown"


def log_event(db: DatabaseAdapter, document_id: int, action: str, status: str, remarks: str | None = None):
    db.insert_one("audit_logs", {"document_id": document_id, "action": action, "status": status, "remarks": remarks})
