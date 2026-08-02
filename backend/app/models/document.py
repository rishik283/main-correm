import json
from sqlalchemy import Column, Integer, String, DateTime, Text, Float
from sqlalchemy.sql import func
from app.core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    document_name = Column(String(255), nullable=False)
    document_type = Column(String(100), nullable=False)
    file_path = Column(String(500), nullable=False)
    uploaded_by = Column(String(150), nullable=False)
    status = Column(String(50), default="Uploaded")
    processing_time = Column(Float, default=0.0)
    file_size = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class ParsedReport(Base):
    __tablename__ = "parsed_reports"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False)
    parsed_data = Column(Text, default="{}")
    validation_status = Column(String(50), default="Pending")
    review_status = Column(String(50), default="Pending")
    reviewed_by = Column(String(150), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False)
    action = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False)
    remarks = Column(Text, nullable=True)
    processing_time = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
