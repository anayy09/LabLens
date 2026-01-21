from sqlalchemy import Column, String, Integer, Float, Boolean, Text, Date, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from app.database import Base
import uuid


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    unit_preference = Column(String(10), default="US")
    theme_preference = Column(String(10), default="system")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan")
    lab_results = relationship("LabResult", back_populates="user", cascade="all, delete-orphan")


class Report(Base):
    __tablename__ = "reports"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    source_type = Column(String(20), nullable=False)  # json, csv, pdf, image
    status = Column(String(20), default="pending")  # pending, processing, extracted, approved, failed
    extraction_error = Column(Text, nullable=True)
    collected_date = Column(Date, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    user = relationship("User", back_populates="reports")
    lab_results = relationship("LabResult", back_populates="report", cascade="all, delete-orphan")


class LabResult(Base):
    __tablename__ = "lab_results"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    report_id = Column(String(36), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    marker_id = Column(String(100), nullable=False, index=True)
    marker_display = Column(String(255), nullable=False)
    value = Column(Float, nullable=False)
    value_text = Column(String(100), nullable=True)
    units = Column(String(50), nullable=True)
    ref_low = Column(Float, nullable=True)
    ref_high = Column(Float, nullable=True)
    collected_date = Column(Date, nullable=False)
    notes = Column(Text, nullable=True)
    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="lab_results")
    report = relationship("Report", back_populates="lab_results")


class MarkerDictionary(Base):
    __tablename__ = "marker_dictionary"
    
    marker_id = Column(String(100), primary_key=True)
    display_name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=True)
    synonyms = Column(ARRAY(String), default=[])
    typical_units = Column(String(50), nullable=True)
    us_units = Column(String(50), nullable=True)
    si_units = Column(String(50), nullable=True)
    description_stub = Column(Text, nullable=True)
    ref_low_typical = Column(Float, nullable=True)
    ref_high_typical = Column(Float, nullable=True)
