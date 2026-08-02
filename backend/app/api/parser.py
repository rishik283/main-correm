import json
import time
from fastapi import APIRouter, Depends, HTTPException
from app.api.auth import get_current_user
from app.core.database import DatabaseAdapter, get_db
from app.schemas.document import ParseResult, ReviewUpdate

router = APIRouter()


@router.post("/process/{document_id}", response_model=ParseResult)
def process_document(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    document = db.find_one("documents", {"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    start = time.time()
    db.update_one("documents", {"id": document_id}, {"status": "Processing"})
    log_event(db, document_id, "Parsing Started", "In Progress", "OCR and parsing started")

    parsed_data = build_placeholder_payload(document["document_type"])
    processing_time = round(time.time() - start, 2)
    db.update_one("documents", {"id": document_id}, {"status": "Parsed", "processing_time": processing_time})

    report = db.find_one("parsed_reports", {"document_id": document_id})
    if not report:
        db.insert_one("parsed_reports", {"document_id": document_id, "parsed_data": json.dumps(parsed_data), "validation_status": "Passed", "review_status": "Pending"})
    else:
        db.update_one("parsed_reports", {"document_id": document_id}, {"parsed_data": json.dumps(parsed_data), "validation_status": "Passed", "review_status": "Pending"})

    log_event(db, document_id, "Parsing Completed", "Completed", "OCR and parsing completed")
    return ParseResult(document_id=document_id, parsed_data=parsed_data, validation_status="Passed", review_status="Pending")


@router.post("/reprocess/{document_id}", response_model=ParseResult)
def reprocess_document(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    document = db.find_one("documents", {"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    log_event(db, document_id, "Reprocessing", "In Progress", "Document reprocessing requested")
    return process_document(document_id=document_id, current_user=current_user, db=db)


@router.get("/result/{document_id}", response_model=ParseResult)
def get_result(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    report = db.find_one("parsed_reports", {"document_id": document_id})
    if not report:
        raise HTTPException(status_code=404, detail="No parsed result found")
    return ParseResult(document_id=document_id, parsed_data=json.loads(report["parsed_data"]), validation_status=report["validation_status"], review_status=report["review_status"])


@router.post("/review/{document_id}")
def update_review(document_id: int, review_data: ReviewUpdate, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    report = db.find_one("parsed_reports", {"document_id": document_id})
    if not report:
        raise HTTPException(status_code=404, detail="No parsed result found")
    update_payload = {"review_status": review_data.review_status, "reviewed_by": review_data.reviewed_by or current_user["email"]}
    if review_data.parsed_data:
        update_payload["parsed_data"] = json.dumps(review_data.parsed_data)
    db.update_one("parsed_reports", {"document_id": document_id}, update_payload)
    log_event(db, document_id, "Manual Review", review_data.review_status, review_data.remarks or "Reviewed")
    return {"message": "Review updated"}


def build_placeholder_payload(document_type: str) -> dict:
    if document_type == "Bank Statement":
        return {
            "bank_name": "Demo Bank",
            "account_holder": "Jane Doe",
            "account_number": "1234567890",
            "ifsc_code": "HDFC0001234",
            "statement_period": "2025-07-01 to 2025-07-31",
            "opening_balance": 10000,
            "closing_balance": 15000,
            "total_credits": 8000,
            "total_debits": 3000,
            "transaction_count": 12,
        }
    if document_type == "Invoice":
        return {"invoice_number": "INV-1001", "invoice_date": "2025-08-01", "vendor_name": "Acme Corp", "customer_name": "Contoso", "gst_number": "27ABCDE1234F1Z5", "invoice_amount": 1200, "tax_amount": 216, "line_items": [{"item": "Consulting", "qty": 1, "amount": 1200}]}
    if document_type == "Salary Slip":
        return {"employee_name": "Jane Doe", "company_name": "Finora", "employee_id": "EMP-001", "pan": "ABCDE1234F", "month": "2025-08", "gross_salary": 90000, "net_salary": 75000, "deductions": 15000, "pf": 5000, "professional_tax": 2000}
    if document_type == "GST Return":
        return {"gstin": "27ABCDE1234F1Z5", "business_name": "Contoso Ltd", "filing_period": "2025-08", "taxable_value": 100000, "cgst": 9000, "sgst": 9000, "igst": 0, "total_tax": 18000}
    if document_type == "Income Tax Return":
        return {"pan": "ABCDE1234F", "assessment_year": "2025-26", "gross_income": 1000000, "tax_paid": 180000, "refund": 0, "total_deductions": 200000, "taxable_income": 800000}
    if document_type == "Balance Sheet":
        return {"total_assets": 5000000, "total_liabilities": 2300000, "equity": 2700000, "current_assets": 1800000, "current_liabilities": 900000, "fixed_assets": 3200000}
    if document_type == "Profit & Loss Statement":
        return {"revenue": 2500000, "gross_profit": 1200000, "operating_expenses": 600000, "net_profit": 600000, "ebitda": 900000}
    return {"raw_text": "No structured data available"}


def log_event(db: DatabaseAdapter, document_id: int, action: str, status: str, remarks: str | None = None):
    db.insert_one("audit_logs", {"document_id": document_id, "action": action, "status": status, "remarks": remarks})
