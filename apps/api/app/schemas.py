from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, date


# Auth schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    unit_preference: str
    theme_preference: str
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    unit_preference: Optional[str] = None
    theme_preference: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Report schemas
class ReportResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_size: Optional[int]
    mime_type: Optional[str]
    source_type: str
    status: str
    extraction_error: Optional[str]
    collected_date: Optional[date]
    uploaded_at: datetime
    processed_at: Optional[datetime]
    result_count: Optional[int] = None

    class Config:
        from_attributes = True


class ReportListResponse(BaseModel):
    reports: List[ReportResponse]
    total: int


# Lab Result schemas
class LabResultBase(BaseModel):
    marker_id: str
    marker_display: str
    value: float
    value_text: Optional[str] = None
    units: Optional[str] = None
    ref_low: Optional[float] = None
    ref_high: Optional[float] = None
    collected_date: Optional[str] = None
    notes: Optional[str] = None


class LabResultCreate(LabResultBase):
    pass


class LabResultUpdate(BaseModel):
    marker_id: Optional[str] = None
    marker_display: Optional[str] = None
    value: Optional[float] = None
    value_text: Optional[str] = None
    units: Optional[str] = None
    ref_low: Optional[float] = None
    ref_high: Optional[float] = None
    collected_date: Optional[date] = None
    notes: Optional[str] = None


class LabResultResponse(LabResultBase):
    id: str
    report_id: str
    is_approved: bool
    created_at: Optional[datetime] = None
    
    # Computed fields
    is_out_of_range: Optional[bool] = None
    delta_from_previous: Optional[float] = None

    class Config:
        from_attributes = True


class LabResultListResponse(BaseModel):
    results: List[LabResultResponse]
    total: int


# Marker schemas
class MarkerDictionaryResponse(BaseModel):
    marker_id: str
    display_name: str
    category: Optional[str]
    synonyms: List[str]
    typical_units: Optional[str]
    us_units: Optional[str]
    si_units: Optional[str]
    description_stub: Optional[str]
    ref_low_typical: Optional[float]
    ref_high_typical: Optional[float]

    class Config:
        from_attributes = True


class MarkerSearchResponse(BaseModel):
    markers: List[MarkerDictionaryResponse]


class MarkerTimelinePoint(BaseModel):
    date: date
    value: float
    units: Optional[str]
    ref_low: Optional[float]
    ref_high: Optional[float]
    report_id: str
    is_out_of_range: bool


class MarkerTimeline(BaseModel):
    marker_id: str
    marker_display: str
    points: List[MarkerTimelinePoint]
    latest_value: float
    latest_date: date
    min_value: float
    max_value: float
    trend: str  # up, down, stable


# AI schemas
class ExplainMarkerRequest(BaseModel):
    marker_id: str
    recent_values: List[float]
    ref_low: Optional[float] = None
    ref_high: Optional[float] = None
    units: Optional[str] = None


class ExplainMarkerResponse(BaseModel):
    explanation: str
    what_it_means: str
    when_to_ask_doctor: str
    disclaimer: str


class GenerateQuestionsRequest(BaseModel):
    selected_markers: List[str]
    trends_summary: str


class GenerateQuestionsResponse(BaseModel):
    questions: List[str]
    disclaimer: str


# Visit Brief schemas
class MarkerSummary(BaseModel):
    marker_id: str
    marker_display: str
    latest_value: float
    units: str
    ref_range: Optional[str]
    status: str  # normal, high, low
    trend: str  # increasing, decreasing, stable


class VisitBriefRequest(BaseModel):
    marker_ids: List[str]
    date_from: Optional[str] = None
    date_to: Optional[str] = None


class VisitBriefResponse(BaseModel):
    summary: List[str]
    questions: List[str]
    disclaimer: str
    marker_summaries: Optional[List[MarkerSummary]] = None


# Dashboard schemas
class DashboardSummary(BaseModel):
    latest_upload: Optional[ReportResponse]
    out_of_range_count: int
    total_markers_tracked: int
    biggest_deltas: List[dict]


class CompareReportsRequest(BaseModel):
    report_id_1: str
    report_id_2: str


class CompareReportsResponse(BaseModel):
    report_1: ReportResponse
    report_2: ReportResponse
    differences: List[dict]
    common_markers: List[str]
