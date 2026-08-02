from typing import Any, Optional
from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    id: int
    document_name: str
    document_type: str
    uploaded_by: str
    status: str
    processing_time: float
    file_size: float


class DocumentOut(BaseModel):
    id: int
    document_name: str
    document_type: str
    file_path: str
    uploaded_by: str
    status: str
    processing_time: float
    file_size: float


class ParseResult(BaseModel):
    document_id: int
    parsed_data: dict[str, Any]
    validation_status: str
    review_status: str


class ReviewUpdate(BaseModel):
    review_status: str
    reviewed_by: str
    remarks: Optional[str] = None
    parsed_data: Optional[dict[str, Any]] = None
