import json
from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import get_current_user
from app.core.database import DatabaseAdapter, get_db

router = APIRouter()


@router.get("")
def list_reports(current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    reports = []
    documents = db.find("documents")
    for document in documents:
        report = db.find_one("parsed_reports", {"document_id": document["id"]})
        if report:
            reports.append({
                "id": report["id"] if "id" in report else document["id"],
                "document_id": document["id"],
                "document_name": document["document_name"],
                "document_type": document["document_type"],
                "status": document["status"],
                "parsed_data": json.loads(report["parsed_data"]),
                "validation_status": report["validation_status"],
                "review_status": report["review_status"],
                "reviewed_by": report.get("reviewed_by"),
            })
    return reports


@router.get("/{report_id}")
def get_report(report_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    report = db.find_one("parsed_reports", {"id": report_id})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    document = db.find_one("documents", {"id": report["document_id"]})
    return {"document": document, "report": report, "parsed_data": json.loads(report["parsed_data"])}


@router.get("/export/pdf/{document_id}")
def export_pdf(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    return {"message": "PDF export ready", "document_id": document_id}


@router.get("/export/excel/{document_id}")
def export_excel(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    return {"message": "Excel export ready", "document_id": document_id}
