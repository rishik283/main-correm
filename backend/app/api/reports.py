import io
import csv
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from app.api.auth import get_current_user
from app.core.database import DatabaseAdapter, get_db

# openpyxl for Excel report generation
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

# reportlab for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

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


@router.get("/{document_id}")
def get_report(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    document = db.find_one("documents", {"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    report = db.find_one("parsed_reports", {"document_id": document_id})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"document": document, "report": report, "parsed_data": json.loads(report["parsed_data"])}


@router.get("/export/csv/{document_id}")
def export_csv(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    doc = db.find_one("documents", {"id": document_id})
    rep = db.find_one("parsed_reports", {"document_id": document_id})
    if not doc or not rep:
        raise HTTPException(status_code=404, detail="Document or report not found")

    parsed_data = json.loads(rep["parsed_data"])
    output = io.StringIO()
    writer = csv.writer(output)

    # Document metadata
    writer.writerow(["AI Financial Document Parser - Report Export"])
    writer.writerow([])
    writer.writerow(["Metadata Field", "Value"])
    writer.writerow(["Document ID", doc["id"]])
    writer.writerow(["Document Name", doc["document_name"]])
    writer.writerow(["Document Type", doc["document_type"]])
    writer.writerow(["Status", doc["status"]])
    writer.writerow(["Uploaded By", doc["uploaded_by"]])
    writer.writerow(["Processing Time (s)", doc.get("processing_time", 0.0)])
    writer.writerow(["Validation Status", rep["validation_status"]])
    writer.writerow(["Review Status", rep["review_status"]])
    writer.writerow(["Reviewed By", rep.get("reviewed_by") or "N/A"])
    writer.writerow([])
    
    # Extracted Fields
    writer.writerow(["Extracted Data Fields", "Value", "Validation Status"])
    val_details = parsed_data.get("_validation_details", {})
    for key, value in parsed_data.items():
        if key in {"_raw_text", "_validation_details"}:
            continue
        field_status = val_details.get(key, {}).get("status", "Passed")
        writer.writerow([key.replace("_", " ").title(), str(value), field_status])

    output.seek(0)
    filename = f"report_{document_id}.csv"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    return StreamingResponse(io.BytesIO(output.getvalue().encode("utf-8")), media_type="text/csv", headers=headers)


@router.get("/export/excel/{document_id}")
def export_excel(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    doc = db.find_one("documents", {"id": document_id})
    rep = db.find_one("parsed_reports", {"document_id": document_id})
    if not doc or not rep:
        raise HTTPException(status_code=404, detail="Document or report not found")

    parsed_data = json.loads(rep["parsed_data"])
    wb = Workbook()
    ws = wb.active
    ws.title = "Report Details"

    # Fonts & Styles
    title_font = Font(name="Arial", size=16, bold=True, color="4F46E5")
    header_font = Font(name="Arial", size=12, bold=True, color="FFFFFF")
    bold_font = Font(name="Arial", size=10, bold=True)
    regular_font = Font(name="Arial", size=10)
    
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    green_fill = PatternFill(start_color="DEF7EC", end_color="DEF7EC", fill_type="solid")
    red_fill = PatternFill(start_color="FDE8E8", end_color="FDE8E8", fill_type="solid")

    # Layout Setup
    ws.merge_cells("A1:C1")
    ws["A1"] = f"AI Financial Document Parser Report - {doc['document_type']}"
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.row_dimensions[1].height = 30

    # Section 1: Metadata
    ws["A3"] = "Metadata"
    ws["A3"].font = Font(size=12, bold=True)
    
    metadata = [
        ("Document ID", doc["id"]),
        ("File Name", doc["document_name"]),
        ("File Size (bytes)", doc.get("file_size", 0.0)),
        ("Uploaded By", doc["uploaded_by"]),
        ("Processing Time (s)", doc.get("processing_time", 0.0)),
        ("Validation Status", rep["validation_status"]),
        ("Review Status", rep["review_status"]),
        ("Reviewed By", rep.get("reviewed_by") or "N/A"),
    ]
    
    row_idx = 4
    for key, val in metadata:
        ws.cell(row=row_idx, column=1, value=key).font = bold_font
        ws.cell(row=row_idx, column=2, value=str(val)).font = regular_font
        row_idx += 1

    # Section 2: Extracted Data Table
    row_idx += 2
    ws.cell(row=row_idx, column=1, value="Extracted Field").font = header_font
    ws.cell(row=row_idx, column=1).fill = header_fill
    ws.cell(row=row_idx, column=2, value="Extracted Value").font = header_font
    ws.cell(row=row_idx, column=2).fill = header_fill
    ws.cell(row=row_idx, column=3, value="Validation Status").font = header_font
    ws.cell(row=row_idx, column=3).fill = header_fill
    ws.row_dimensions[row_idx].height = 24
    
    start_table_row = row_idx + 1
    row_idx += 1
    
    val_details = parsed_data.get("_validation_details", {})
    for key, val in parsed_data.items():
        if key in {"_raw_text", "_validation_details"}:
            continue
        field_status = val_details.get(key, {}).get("status", "Passed")
        
        c1 = ws.cell(row=row_idx, column=1, value=key.replace("_", " ").title())
        c2 = ws.cell(row=row_idx, column=2, value=str(val))
        c3 = ws.cell(row=row_idx, column=3, value=field_status)
        
        c1.font = regular_font
        c2.font = regular_font
        c3.font = bold_font
        c3.alignment = Alignment(horizontal="center")
        
        # Colorize validation status
        if field_status == "Passed":
            c3.fill = green_fill
        else:
            c3.fill = red_fill
            
        row_idx += 1

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 3, 15)

    # Save to memory stream
    excel_stream = io.BytesIO()
    wb.save(excel_stream)
    excel_stream.seek(0)

    filename = f"report_{document_id}.xlsx"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers
    )


@router.get("/export/pdf/{document_id}")
def export_pdf(document_id: int, current_user: dict = Depends(get_current_user), db: DatabaseAdapter = Depends(get_db)):
    doc = db.find_one("documents", {"id": document_id})
    rep = db.find_one("parsed_reports", {"document_id": document_id})
    if not doc or not rep:
        raise HTTPException(status_code=404, detail="Document or report not found")

    parsed_data = json.loads(rep["parsed_data"])
    pdf_buffer = io.BytesIO()

    # Setup reportlab document
    doc_template = SimpleDocTemplate(
        pdf_buffer,
        pagesize=letter,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#4F46E5'),
        spaceAfter=15
    )
    section_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#1E1B4B'),
        spaceBefore=15,
        spaceAfter=8
    )
    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14
    )
    bold_body_style = ParagraphStyle(
        'BoldBodyText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14
    )

    story = []

    # Title
    story.append(Paragraph(f"AI Parser Report - {doc['document_type']}", title_style))
    story.append(Paragraph(f"Document Name: {doc['document_name']}", body_style))
    story.append(Paragraph(f"Uploaded By: {doc['uploaded_by']}", body_style))
    story.append(Paragraph(f"Status: {doc['status']}", body_style))
    story.append(Spacer(1, 15))

    # Section 1: Overview
    story.append(Paragraph("System Overview Details", section_style))
    overview_data = [
        [Paragraph("Metadata Attribute", bold_body_style), Paragraph("Attribute Value", bold_body_style)],
        [Paragraph("Document ID", body_style), Paragraph(str(doc["id"]), body_style)],
        [Paragraph("Processing Duration", body_style), Paragraph(f"{doc.get('processing_time', 0.0)} seconds", body_style)],
        [Paragraph("Validation Rating", body_style), Paragraph(rep["validation_status"], body_style)],
        [Paragraph("Manual Approval Status", body_style), Paragraph(rep["review_status"], body_style)],
        [Paragraph("Reviewed By User", body_style), Paragraph(rep.get("reviewed_by") or "N/A", body_style)]
    ]
    overview_table = Table(overview_data, colWidths=[200, 300])
    overview_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.HexColor('#F3F4F6')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(overview_table)
    story.append(Spacer(1, 15))

    # Section 2: Extracted Information
    story.append(Paragraph("Extracted Fields & Verification Status", section_style))
    
    extracted_data = [
        [Paragraph("Extracted Fields", bold_body_style), Paragraph("Parsed Value", bold_body_style), Paragraph("Verification", bold_body_style)]
    ]

    val_details = parsed_data.get("_validation_details", {})
    for key, val in parsed_data.items():
        if key in {"_raw_text", "_validation_details"}:
            continue
        
        field_status = val_details.get(key, {}).get("status", "Passed")
        badge_color = '#059669' if field_status == "Passed" else '#DC2626'
        
        status_paragraph = Paragraph(
            f"<font color='{badge_color}'><b>{field_status}</b></font>",
            body_style
        )
        
        extracted_data.append([
            Paragraph(key.replace("_", " ").title(), body_style),
            Paragraph(str(val), body_style),
            status_paragraph
        ])

    data_table = Table(extracted_data, colWidths=[150, 250, 100])
    data_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(data_table)

    # Build PDF
    doc_template.build(story)
    pdf_buffer.seek(0)

    filename = f"report_{document_id}.pdf"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers=headers)
